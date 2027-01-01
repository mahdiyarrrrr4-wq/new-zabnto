FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
# PUBLIC_* values are read at runtime by the Node adapter, so no build args are needed.
RUN npm run build

FROM node:22-alpine
WORKDIR /app
ENV NODE_ENV=production PORT=3000
COPY --from=build /app/build ./build
COPY --from=build /app/package.json ./
RUN npm install --omit=dev --no-audit --no-fund
EXPOSE 3000
CMD ["node", "build"]
