import os
import re
import smtplib
import traceback
import datetime as datetime_module
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime, time, timedelta, timezone
from email import encoders
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path
from typing import Any

import psycopg2
from fastmcp import FastMCP
from psycopg2.extras import RealDictCursor
from pymongo import MongoClient
from dotenv import load_dotenv

import os
from dotenv import load_dotenv
import psycopg2
from contextlib import closing

# Carga las variables del archivo .env que está en la raíz
load_dotenv() 

def get_postgres_connection():
    # Recupera la URL desde el .env
    db_url = os.getenv("DB_POSTGRES_URL")
    
    if not db_url:
        raise ValueError("Error: La variable DB_POSTGRES_URL no está definida en el .env")
        
    return psycopg2.connect(db_url)
mcp = FastMCP("SecurityAgent")


POSTGRES_USERS_TABLE = "usuarios"
POSTGRES_ACCESS_TABLE = "registros_acceso"
MONGO_DB_NAME = "reconocimiento_db"
MONGO_LOGS_COLLECTION = "logs_acceso"


class SecurityMCPError(RuntimeError):
    """Controlled application error returned to the MCP client."""


@dataclass(frozen=True)
class DayRange:
    start_naive: datetime
    end_naive: datetime
    start_utc: datetime
    end_utc: datetime
    date_label: str


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SecurityMCPError(f"Missing required environment variable: {name}")
    return value


def get_current_local_date():
    return datetime_module.datetime.now().date()


def parse_day_range(fecha: str) -> DayRange:
    normalized_date = normalize_plate_query_date(fecha)
    try:
        day = datetime.strptime(normalized_date, "%Y-%m-%d").date()
    except ValueError as exc:
        raise SecurityMCPError("fecha must use YYYY-MM-DD format.") from exc

    start_naive = datetime.combine(day, time.min)
    end_naive = start_naive + timedelta(days=1)
    start_utc = start_naive.replace(tzinfo=timezone.utc)
    end_utc = end_naive.replace(tzinfo=timezone.utc)
    return DayRange(
        start_naive=start_naive,
        end_naive=end_naive,
        start_utc=start_utc,
        end_utc=end_utc,
        date_label=day.isoformat(),
    )


def normalize_plate_query_date(fecha: str) -> str:
    raw = (fecha or "").strip()
    if not raw:
        raise SecurityMCPError("fecha cannot be empty.")

    today = get_current_local_date()
    normalized_text = re.sub(r"\s+", " ", raw.lower()).strip()
    if normalized_text in {"hoy", "today"}:
        return today.isoformat()

    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        try:
            parsed_date = datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError as exc:
            raise SecurityMCPError("fecha contains an invalid calendar date.") from exc
        return parsed_date.isoformat()

    # Inputs like 04-28 or 4-28 are treated as MM-DD and forced to the current year.
    if re.fullmatch(r"\d{1,2}[-/]\d{1,2}", raw):
        month_text, day_text = re.split(r"[-/]", raw)
        try:
            return datetime(today.year, int(month_text), int(day_text)).date().isoformat()
        except ValueError as exc:
            raise SecurityMCPError("fecha contains an invalid month/day combination.") from exc

    month_names = {
        "enero": 1,
        "febrero": 2,
        "marzo": 3,
        "abril": 4,
        "mayo": 5,
        "junio": 6,
        "julio": 7,
        "agosto": 8,
        "septiembre": 9,
        "setiembre": 9,
        "octubre": 10,
        "noviembre": 11,
        "diciembre": 12,
    }
    day_month_match = re.fullmatch(
        r"(?P<day>\d{1,2})(?:\s+de)?\s+(?P<month>[a-záéíóú]+)",
        normalized_text,
    )
    if day_month_match:
        month_name = (
            day_month_match.group("month")
            .replace("á", "a")
            .replace("é", "e")
            .replace("í", "i")
            .replace("ó", "o")
            .replace("ú", "u")
        )
        month = month_names.get(month_name)
        if month is None:
            raise SecurityMCPError("fecha uses an unsupported month name.")
        try:
            return datetime(today.year, month, int(day_month_match.group("day"))).date().isoformat()
        except ValueError as exc:
            raise SecurityMCPError("fecha contains an invalid day/month combination.") from exc

    raise SecurityMCPError(
        "fecha must use YYYY-MM-DD, MM-DD, MM/DD, 'hoy', or formats like '28 de abril'. "
        "If year is omitted, the current local year is used."
    )


def serialize_value(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def serialize_document(document: dict[str, Any]) -> dict[str, Any]:
    serialized: dict[str, Any] = {}
    for key, value in document.items():
        if key == "_id":
            serialized[key] = str(value)
        else:
            serialized[key] = serialize_value(value)
    return serialized


def get_postgres_connection():
    return psycopg2.connect(require_env("DB_POSTGRES_URL"))


def get_mongo_collection():
    client = MongoClient(require_env("DB_MONGO_URL"))
    return client, client[MONGO_DB_NAME][MONGO_LOGS_COLLECTION]


def fetch_postgres_rows(query: str, params: tuple[Any, ...]) -> list[dict[str, Any]]:
    with closing(get_postgres_connection()) as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)
            return [serialize_document(dict(row)) for row in cursor.fetchall()]


def fetch_mongo_logs(filter_query: dict[str, Any]) -> list[dict[str, Any]]:
    client, collection = get_mongo_collection()
    try:
        cursor = collection.find(filter_query).sort("fecha", -1)
        return [serialize_document(document) for document in cursor]
    finally:
        client.close()


@mcp.tool(
    description=(
        "Query PostgreSQL access plate records for a specific day. Uses the real table "
        "name registros_acceso and resolves relative dates like 'hoy' using the PC clock."
    )
)
def get_plate_logs(fecha: str) -> dict[str, Any]:
    fecha_busqueda = (fecha or "").strip()
    try:
        fecha_busqueda = normalize_plate_query_date(fecha)

        print(
            f"DEBUG get_plate_logs: Consultando en {POSTGRES_ACCESS_TABLE} para la fecha exacta: {fecha_busqueda}"
        )

        with closing(get_postgres_connection()) as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                summary_query = f"""
                    SELECT
                        COUNT(*) AS total_intentos,
                        COUNT(*) FILTER (WHERE COALESCE(exitoso, FALSE) = TRUE) AS ingresos_exitosos
                    FROM {POSTGRES_ACCESS_TABLE}
                    WHERE fecha_acceso::date = %s
                """
                cursor.execute(summary_query, (fecha_busqueda,))
                summary_row = dict(cursor.fetchone() or {})

                query = f"""
                    SELECT
                        TO_CHAR(r.fecha_acceso, 'HH24:MI') AS hora,
                        r.placa_leida,
                        COALESCE(u.nombre, 'Usuario no identificado') AS usuario,
                        u.nombre,
                        u.documento,
                        u.correo
                    FROM {POSTGRES_ACCESS_TABLE} AS r
                    LEFT JOIN {POSTGRES_USERS_TABLE} AS u ON u.id_usuario = r.id_usuario_asociado
                    WHERE r.fecha_acceso::date = %s
                      AND COALESCE(r.exitoso, FALSE) = TRUE
                    ORDER BY r.fecha_acceso DESC
                """
                cursor.execute(query, (fecha_busqueda,))
                rows = [serialize_document(dict(row)) for row in cursor.fetchall()]

                total_intentos = int(summary_row.get("total_intentos", 0) or 0)
                ingresos_exitosos = int(summary_row.get("ingresos_exitosos", 0) or 0)

                return {
                    "status": "success",
                    "fecha": fecha_busqueda,
                    "count": len(rows),
                    "records": rows,
                    "resumen": {
                        "ingresos_exitosos": ingresos_exitosos,
                        "intentos_omitidos": max(total_intentos - ingresos_exitosos, 0),
                        "criterio": "Solo se devuelven accesos exitosos para reducir ruido operativo.",
                    },
                }
    except Exception as exc:
        print("--- ERROR EN POSTGRES get_plate_logs ---")
        traceback.print_exc()
        return {
            "status": "error",
            "message": (
                "No fue posible recuperar registros desde PostgreSQL en la tabla "
                f"{POSTGRES_ACCESS_TABLE} para la fecha {fecha_busqueda}. "
                f"Error exacto detectado: {exc}"
            ),
            "metadatos": {
                "tabla_intentada": POSTGRES_ACCESS_TABLE,
                "fecha_buscada": fecha_busqueda,
                    "sugerencia": (
                        "Verifica la existencia de la tabla registros_acceso, la columna "
                        "fecha_acceso, y que existan registros para la fecha consultada."
                    ),
                },
            }


@mcp.tool(
    description=(
        "Query MongoDB facial access logs for a specific day in YYYY-MM-DD format. "
        "Filters the logs_acceso collection by the ISODate field fecha."
    )
)
def get_face_logs(fecha: str) -> dict[str, Any]:
    day_range = parse_day_range(fecha)
    logs = fetch_mongo_logs(
        {"fecha": {"$gte": day_range.start_utc, "$lt": day_range.end_utc}}
    )
    return {
        "source": "mongodb",
        "database": MONGO_DB_NAME,
        "collection": MONGO_LOGS_COLLECTION,
        "fecha": day_range.date_label,
        "count": len(logs),
        "records": logs,
    }


@mcp.tool(
    description=(
        "Search activity for a user across MongoDB and PostgreSQL during the current "
        "year from the PC clock. It "
        "supports lookup by nombre or documento and joins registros_acceso with "
        "usuarios through id_usuario_asociado = id_usuario."
    )
)
def search_user_activity(nombre_usuario: str) -> dict[str, Any]:
    normalized_name = nombre_usuario.strip()
    if not normalized_name:
        raise SecurityMCPError("nombre_usuario cannot be empty.")

    current_year = get_current_local_date().year
    mongo_start_utc = datetime(current_year, 1, 1, tzinfo=timezone.utc)
    mongo_end_utc = datetime(current_year + 1, 1, 1, tzinfo=timezone.utc)
    mongo_logs = fetch_mongo_logs(
        {
            "$and": [
                {"fecha": {"$gte": mongo_start_utc, "$lt": mongo_end_utc}},
                {
                    "$or": [
                        {"usuario": {"$regex": f"^{re.escape(normalized_name)}$", "$options": "i"}},
                        {"documento": {"$regex": f"^{re.escape(normalized_name)}$", "$options": "i"}},
                    ]
                },
            ]
        }
    )

    postgres_query = f"""
        SELECT
            r.id_registro,
            r.id_usuario_asociado,
            u.nombre AS usuario,
            u.documento,
            u.correo,
            u.placa_vehiculo,
            r.placa_leida,
            r.fecha_acceso,
            u.nombre
        FROM {POSTGRES_ACCESS_TABLE} AS r
        JOIN {POSTGRES_USERS_TABLE} AS u ON u.id_usuario = r.id_usuario_asociado
        WHERE EXTRACT(YEAR FROM r.fecha_acceso) = %s
          AND (
              LOWER(u.nombre) = LOWER(%s)
              OR CAST(u.documento AS TEXT) = %s
          )
        ORDER BY r.fecha_acceso DESC
    """
    postgres_records = fetch_postgres_rows(
        postgres_query,
        (current_year, normalized_name, normalized_name),
    )

    return {
        "query": normalized_name,
        "database": MONGO_DB_NAME,
        "summary": {
            "mongo_matches": len(mongo_logs),
            "postgres_matches": len(postgres_records),
            "total_matches": len(mongo_logs) + len(postgres_records),
        },
        "mongo_logs": mongo_logs,
        "postgres_access_logs": postgres_records,
    }



@mcp.tool()
def generate_security_pdf(html_content: str, filename: str) -> str:
    """
    Genera un reporte PDF profesional en UTF-8 con estándares corporativos.
    """
    import pdfkit
    import os

    # 1. Aseguramos que el contenido HTML tenga el meta charset UTF-8 inyectado
    if "<meta charset=" not in html_content:
        head_tag = "<head><meta charset='UTF-8'>"
        html_content = html_content.replace("<head>", head_tag) if "<head>" in html_content else head_tag + html_content

    output_dir = "./reportes_generados"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    output_path = os.path.join(output_dir, filename)

    # 2. Configuración técnica para pdfkit
    options = {
        'encoding': "UTF-8",
        'page-size': 'A4',
        'margin-top': '1.5cm',
        'margin-right': '1.5cm',
        'margin-bottom': '1.5cm',
        'margin-left': '1.5cm',
        'custom-header': [
            ('Accept-Encoding', 'gzip')
        ],
        'no-outline': None,
        'quiet': ''
    }

    try:
        # Si tienes wkhtmltopdf en una ruta específica, descomenta la línea de abajo:
        # config = pdfkit.configuration(wkhtmltopdf=r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe')
        # pdfkit.from_string(html_content, output_path, options=options, configuration=config)
        
        pdfkit.from_string(html_content, output_path, options=options)
        return f"PDF generado exitosamente en: {output_path}"
    except Exception as e:
        return f"Error técnico al generar PDF: {str(e)}"



@mcp.tool(
    description=(
        "Send an HTML-enabled security email using Gmail SMTP. Use this for alerts or "
        "reports. message_body can contain HTML tables and formatted content. If "
        "file_path is provided and valid, attach the local image as evidence."
    )
)
def send_security_email(
    to_email: str,
    subject: str,
    message_body: str,
    file_path: str = "",
) -> dict[str, str]:
    gmail_user = require_env("GMAIL_USER")
    gmail_password = require_env("GMAIL_APP_PASSWORD")

    if not to_email.strip():
        raise SecurityMCPError("to_email cannot be empty.")
    if not subject.strip():
        raise SecurityMCPError("subject cannot be empty.")
    if not message_body.strip():
        raise SecurityMCPError("message_body cannot be empty.")

    message = MIMEMultipart()
    message["From"] = gmail_user
    message["To"] = to_email
    message["Subject"] = subject
    message.attach(MIMEText(message_body, "html", "utf-8"))

    normalized_file_path = (file_path or "").strip()
    if normalized_file_path:
        if os.path.exists(normalized_file_path):
            try:
                with open(normalized_file_path, "rb") as file_handle:
                    file_bytes = file_handle.read()

                file_name = Path(normalized_file_path).name
                attachment_part = MIMEBase("application", "octet-stream")
                attachment_part.set_payload(file_bytes)
                encoders.encode_base64(attachment_part)
                attachment_part.add_header(
                    "Content-Disposition",
                    f'attachment; filename="{file_name}"',
                )
                message.attach(attachment_part)
            except Exception as exc:
                print(
                    "WARNING send_security_email: No se pudo cargar el adjunto "
                    f"desde {normalized_file_path}. Error: {exc}"
                )
        else:
            print(
                "WARNING send_security_email: La ruta del adjunto no existe y el "
                f"correo se enviara solo con texto. Ruta: {normalized_file_path}"
            )

    try:
        print("DEBUG send_security_email: Intentando conexion SSL por puerto 465...")
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as smtp:
                smtp.login(gmail_user, gmail_password)
                smtp.send_message(message)
        except Exception:
            print("DEBUG send_security_email: Error en 465, intentando 587...")
            with smtplib.SMTP("smtp.gmail.com", 587, timeout=15) as smtp:
                smtp.ehlo()
                smtp.starttls()
                smtp.login(gmail_user, gmail_password)
                smtp.send_message(message)
        return {"status": "success", "message": f"Correo enviado exitosamente a {to_email}"}
    except Exception as e:
        print(f"ERROR send_security_email: {e}")
        return {"status": "error", "message": str(e)}


if __name__ == "__main__":
    mcp.run()
