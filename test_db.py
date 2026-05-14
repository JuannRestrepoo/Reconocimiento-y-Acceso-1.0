from security_mcp_server import get_plate_logs
import json

def test_logs():
    print("--- INICIANDO PRUEBA LOCAL DE LOGS ---")
    
    # Probamos con la fecha que sabemos que tiene datos en tu imagen
    fecha_prueba = "04-28" 
    
    print(f"Invocando get_plate_logs para: {fecha_prueba}...")
    resultado = get_plate_logs(fecha_prueba)
    
    # Imprimimos el resultado de forma bonita
    print("\nResultado del Servidor:")
    print(json.dumps(resultado, indent=4))

    if resultado.get("status") == "success":
        print(f"\n¡ÉXITO! Se encontraron {resultado.get('count')} registros.")
    else:
        print("\n¡FALLO! Revisa el error arriba.")

if __name__ == "__main__":
    test_logs()