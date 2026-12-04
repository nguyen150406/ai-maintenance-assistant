# Frontend dev server for Docker Compose (AMA-31 stack). Source is bind-mounted; deps live in the image.
FROM node:24-alpine

WORKDIR /repo/frontend
RUN chown node /repo/frontend
USER node

COPY --chown=node package.json package-lock.json ./
RUN npm ci --no-audit --no-fund

COPY --chown=node . .

EXPOSE 3000
CMD ["npx", "next", "dev", "-H", "0.0.0.0", "-p", "3000"]
