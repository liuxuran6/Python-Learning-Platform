FROM node:20-alpine

WORKDIR /app

# 安装依赖
COPY package.json package-lock.json ./
RUN npm ci --only=production

# 复制源码
COPY . .

# 构建 Next.js
RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
