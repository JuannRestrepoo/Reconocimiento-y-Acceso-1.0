FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
# El comando para desarrollo
CMD ["npm", "start"]