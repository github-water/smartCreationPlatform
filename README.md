# 🚀 智创平台 (Smart Creation Platform)

AI 驱动的智能内容创作平台，基于 Gradio 构建，采用严格分层架构。

## 项目结构

```
smartCreationPlatform/
├── app.py                      # 入口层：启动 Gradio server
├── requirements.txt
├── .env.example
│
├── config/                     # 配置层：所有配置的唯一来源
│   ├── settings.py             # 全局设置（环境变量、路径）
│   ├── model_config.py         # AI 模型注册表
│   └── prompt_config.py        # Prompt 模板注册表
│
├── tools/                      # 工具层：无业务逻辑的通用工具
│   ├── logger.py               # 统一日志
│   ├── http_client.py          # HTTP 客户端（重试/超时）
│   ├── file_utils.py           # 文件读写工具
│   └── text_utils.py           # 文本处理工具
│
├── services/                   # 服务层：对接第三方 AI 服务
│   ├── base_llm_service.py     # LLM 抽象基类（接口契约）
│   ├── openai_service.py       # OpenAI / 兼容协议实现
│   └── service_factory.py      # 服务工厂（懒加载单例）
│
├── business/                   # 业务层：创作场景逻辑
│   ├── base_handler.py         # 处理器抽象基类
│   ├── article/
│   │   └── article_handler.py  # 文章创作
│   ├── image/
│   │   └── image_handler.py    # AI 绘画提示词
│   └── video/
│       └── video_handler.py    # 视频脚本
│
├── ui/                         # UI 层：纯 Gradio 组件，不含业务逻辑
│   ├── components/
│   │   ├── model_selector.py   # 可复用模型选择器
│   │   └── output_box.py       # 可复用输出展示区
│   └── pages/
│       ├── article_page.py     # 文章创作页
│       ├── image_page.py       # 图片提示词页
│       └── video_page.py       # 视频脚本页
│
└── outputs/                    # 生成内容自动保存目录（运行时创建）
    ├── article/
    ├── image/
    └── video/
```

## 分层依赖规则

```
入口层 (app.py)
  └── UI 层 (ui/)
        └── 业务层 (business/)
              └── 服务层 (services/)
                    └── 工具层 (tools/)
                          └── 配置层 (config/)
```

**严格单向依赖，禁止跨层或反向调用。**

## 快速开始

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置环境变量
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY 等

# 3. 启动
python app.py
# 浏览器访问 http://localhost:7860
```

## 扩展指南

### 新增 AI 模型
编辑 `config/model_config.py`，在 `_register_defaults()` 中添加 `ModelProfile`，无需改动其他代码。

### 新增创作场景
1. 在 `config/prompt_config.py` 注册 Prompt 模板
2. 在 `business/` 下新建子目录，继承 `BaseHandler` 实现 `handle()` 和 `stream_handle()`
3. 在 `ui/pages/` 下新建页面文件，调用业务处理器
4. 在 `app.py` 的 `build_app()` 中挂载新页面

### 新增服务商
1. 继承 `BaseLLMService` 实现四个抽象方法
2. 在 `ServiceFactory._bootstrap()` 中注册
3. 在 `ModelConfig` 中为对应模型设置 `provider` 字段
