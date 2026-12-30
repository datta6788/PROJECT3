# Development image: Node.js is brought into the container with the app.
FROM node:22-bookworm-slim

WORKDIR /app
RUN chown node:node /app
USER node

# Install exactly the versions recorded in our lockfile. Keeping this layer
# separate allows Docker to cache dependencies when only source code changes.
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci --include=optional

# Copy the frontend source and tests, not the host's installed dependencies.
COPY --chown=node:node . .

EXPOSE 5173

# Listen inside the container; Compose limits host access to loopback.
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173", "--strictPort"]
