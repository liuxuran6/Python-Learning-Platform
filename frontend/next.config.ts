import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  turbopack: {
    resolveAlias: {},
  },
  webpack: (config, { isServer, webpack }) => {
    // Pyodide 的 .mjs 里 `import "node:child_process"` 是给 Node 版走的分支，
    // 浏览器 / Web Worker 环境下永远不会执行到，但 webpack 仍会解析这些引用。
    // 把 `node:` 前缀的内置模块用 IgnorePlugin 忽略掉。
    if (!isServer) {
      config.plugins = config.plugins || [];
      config.plugins.push(
        new webpack.IgnorePlugin({
          resourceRegExp: /^node:(child_process|fs|fs\/promises|path|crypto|stream|os|tty|url|vm|module|worker_threads|net|http|https|zlib|util)$/,
        }),
      );

      // 兜底：把裸模块名也 stub 掉（万一有包写成 require('child_process')）
      config.resolve = config.resolve || {};
      config.resolve.fallback = {
        ...(config.resolve.fallback || {}),
        child_process: false,
        fs: false,
        path: false,
        crypto: false,
        stream: false,
        os: false,
        tty: false,
        url: false,
        vm: false,
        module: false,
        worker_threads: false,
        net: false,
      };
    }
    return config;
  },
};

export default nextConfig;