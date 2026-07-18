FROM node:20-alpine

WORKDIR /app

# 安装依赖（包含 devDeps，Next.js build 需要 TypeScript / Tailwind 等）
COPY package.json package-lock.json ./
RUN npm ci

# 复制源码
COPY . .

# 构建 Next.js
RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
