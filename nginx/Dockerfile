# Легкий офіційний образ Nginx
FROM nginx:1.27-alpine

# Видаляємо дефолтний конфіг і кладемо власний
RUN rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/default.conf
