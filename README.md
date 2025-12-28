# ComfyUI 智谱AI助手插件 - Anuo

一个用于调用智谱清言 GLM 系列大模型的 ComfyUI 自定义节点集。

## 节点列表

### 1. 智谱AI助手-Anuo
文本对话节点，支持智谱全系列大模型。

### 2. 智谱视觉AI助手-Anuo
视觉理解节点，支持图像、视频分析。

## 功能特性

### 智谱AI助手
- 支持 GLM-4 全系列模型（glm-4-plus, glm-4, glm-4-flash, glm-4-flashx, glm-4-air, glm-4-airx, glm-4-long 等）
- 支持 GLM-4.5 全系列模型（glm-4.5-all, glm-4.5, glm-4.5-flash, glm-4.5-flashx, glm-4.5-air）
- 可自定义 API Key 和 API 地址
- 支持流式输出模式
- 支持多轮对话上下文
- 可调节温度、Top-P、最大 Token 等参数
- 全中文界面

### 智谱视觉AI助手
- 支持 GLM-4V 全系列视觉模型（glm-4v, glm-4v-plus, glm-4v-flash）
- 四种输入方式：图像、视频、文本、文件
- 支持自定义文件目录批量读取
- 支持 Base64 和 URL 两种传输方式
- 自动识别图片和视频格式
- 全中文界面

## 安装方法

### 1. 将插件放到 ComfyUI 的 custom_nodes 目录

```bash
# Windows 示例
复制 comfyui-anuo-api 文件夹到：
ComfyUI/custom_nodes/

# 或使用 git clone
cd ComfyUI/custom_nodes/
git clone <仓库地址> comfyui-anuo-api
```

### 2. 安装依赖

在 ComfyUI 目录下打开终端，执行：

```bash
pip install -r custom_nodes/comfyui-anuo-api/requirements.txt
```

或直接安装：

```bash
pip install zhipuai
```

国内用户可使用清华镜像加速：

```bash
pip install zhipuai -i https://pypi.tuna.tsinghua.edu.cn/simple
```

### 3. 重启 ComfyUI

重启 ComfyUI 后，在节点搜索框中输入「智谱」或「Anuo」即可找到节点。

## 使用说明

### 1. 获取 API Key

访问 [智谱AI开放平台](https://open.bigmodel.cn/) 注册账号并获取 API Key。

### 2. 智谱AI助手参数说明

| 参数 | 说明 |
|------|------|
| 🔑API密钥 | 智谱AI的API密钥（必填） |
| 🌐API地址 | API基础地址，默认官方地址 |
| 🤖模型 | 选择要使用的模型 |
| 💬用户消息 | 发送给AI的消息内容 |
| 🎯系统提示词 | 定义AI的角色和行为 |
| 🌡️温度 | 控制输出的随机性 (0-2) |
| 🎲核采样 | 核采样参数，控制输出多样性 |
| 📏最大Token数 | 生成内容的最大长度 |
| ♾️启用流式输出 | 是否启用流式输出 |
| 📜对话上下文 | 用于多轮对话的JSON格式历史 |

### 3. 智谱视觉AI助手参数说明

| 参数 | 说明 |
|------|------|
| 🔑API密钥 | 智谱AI的API密钥（必填） |
| 🌐API地址 | API基础地址，默认官方地址 |
| 🤖模型 | 选择要使用的视觉模型 |
| 📝文本提示 | 发送给AI的文本提示/问题 |
| 🎯系统提示词 | 定义AI的角色和行为 |
| 🖼️图像 | **ComfyUI图像输入端点**（可连接Load Image、KSampler等节点） |
| 🎬视频 | **ComfyUI视频输入端点**（可连接Load Video等视频节点） |
| 🎬抽取帧数 | 从视频中抽取的帧数（1-100帧，默认8） |
| 📁文件路径 | 自定义文件路径（支持图片、视频、文档） |
| 📁文件目录 | 自定义文件目录，自动读取目录下的文件 |
| 🔧传输方式 | 图像/视频的传输方式（自动/Base64/URL） |
| 🌡️温度 | 控制输出的随机性 (0-2) |
| 🎲核采样 | 核采样参数，控制输出多样性 |
| 📏最大Token数 | 生成内容的最大长度 |
| ♾️启用流式输出 | 是否启用流式输出 |

**注意**：
- 🖼️图像输入端点可以直接连接ComfyUI中的图像节点（如Load Image、VAE Decode、KSampler等）
- 🎬视频输入端点可以直接连接ComfyUI中的视频节点（如Load Video、VHS_Load Video等）

### 4. 输出说明

- **回复信息**：AI 返回的回复内容
- **处理信息**：包含状态、使用的模型、Token 使用量、输入文件信息等

## 支持的模型

### GLM-4.5 系列
- `glm-4.5-all` - 最强全能模型
- `glm-4.5` - 通用大模型
- `glm-4.5-flash` - 高速模型
- `glm-4.5-flashx` - 超高速模型
- `glm-4.5-air` - 轻量模型

### GLM-4 系列
- `glm-4-plus` - 最强模型
- `glm-4` - 通用大模型
- `glm-4-flash` - 高速模型
- `glm-4-flashx` - 超高速模型
- `glm-4-air` - 轻量模型
- `glm-4-airx` - 超轻量模型
- `glm-4-long` - 长文本模型

### GLM-4V 视觉系列
- `glm-4v` - 通用视觉模型
- `glm-4v-plus` - 增强视觉模型
- `glm-4v-flash` - 高速视觉模型

### GLM-4.6V 视觉系列
- `glm-4.6v` - 最新通用视觉模型（默认）
- `glm-4.6v-flash` - 最新高速视觉模型

### 旧版系列
- `glm-3-turbo` - 旧版高速模型

## 常见问题

**Q: 提示「zhipuai 库未安装」怎么办？**

A: 执行 `pip install zhipuai` 安装依赖。

**Q: API Key 在哪里获取？**

A: 访问 https://open.bigmodel.cn/ 注册并获取。

**Q: 提示 401 错误？**

A: 检查 API Key 是否正确复制，或 Key 是否已过期。

**Q: 视觉节点支持哪些图像格式？**

A: 支持 JPG、PNG、GIF、WebP、BMP 等常见格式。

**Q: 视觉节点支持哪些视频格式？**

A: 支持 MP4、AVI、MOV、WebM、MKV 等常见格式。

## 许可证

MIT License
