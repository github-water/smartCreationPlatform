---
name: project-code
description: 智创平台（smartCreationPlatform）项目专属编码指南。当在此项目中进行任何代码编写、功能扩展、模块新增、Bug 修复时使用。提供项目分层架构规则、目录结构、编码规范、扩展模式，确保所有 AI 编码行为与项目设计一致。
---

# 智创平台编码指南

## 项目概述

基于 Gradio 的 AI 驱动内容创作平台，严格采用 **六层单向依赖架构**。

## 目录结构

```
smartCreationPlatform/
├── app.py                          # 入口层：唯一启动点
├── config/                         # 配置层
│   ├── settings.py                 # 全局设置（环境变量/路径）
│   ├── model_config.py             # 模型注册表
│   └── prompt_config.py            # Prompt 模板注册表
├── tools/                          # 工具层
│   ├── logger.py                   # 统一日志
│   ├── http_client.py              # HTTP 客户端
│   ├── file_utils.py               # 文件工具
│   └── text_utils.py               # 文本工具
├── services/                       # 服务层
│   ├── base_llm_service.py         # LLM 抽象基类
│   ├── openai_service.py           # OpenAI 实现
│   └── service_factory.py          # 服务工厂
├── business/                       # 业务层
│   ├── base_handler.py             # 处理器抽象基类
│   ├── article/article_handler.py  # 文章创作
│   ├── image/image_handler.py      # 图片提示词
│   └── video/video_handler.py      # 视频脚本
├── ui/                             # UI 层
│   ├── components/                 # 可复用组件
│   │   ├── model_selector.py
│   │   └── output_box.py
│   └── pages/                      # 页面（每个场景一个文件）
│       ├── article_page.py
│       ├── image_page.py
│       └── video_page.py
└── outputs/                        # 运行时生成，勿提交
```

## 分层架构规则（最高优先级）

```
入口层(app.py) → UI层(ui/) → 业务层(business/) → 服务层(services/) → 工具层(tools/) → 配置层(config/)
```

**强制约束：**
- 依赖方向严格单向，**禁止跨层调用、禁止反向调用**
- UI 层：只调用业务层，不感知 LLM/HTTP 细节
- 业务层：只调用服务层，不直接 import `openai` / `requests`
- 服务层：只调用工具层和配置层，不含业务判断
- 工具层：零业务依赖，可被任意上层安全调用
- 配置层：无任何依赖，所有配置的唯一来源

## 核心编码规范

### 通用规范
- Python 3.10+，使用 `X | Y` 联合类型注解（不用 `Union[X, Y]`）
- 使用 `from __future__ import annotations` 仅在必要时引入
- 所有模块顶部写明职责注释
- 使用 `get_logger(__name__)` 获取 logger，禁止 `print()` 调试
- 配置值从 `config.settings` 读取，禁止硬编码路径/密钥/URL

### 数据结构规范
- 跨层传递数据使用 `@dataclass`（已定义：`CreationRequest`、`CreationResult`、`LLMRequest`、`LLMResponse`）
- 不在层间传递原始 dict，使用定义好的数据类

### 错误处理规范
- 业务层用 `CreationResult.fail(error_msg)` 返回错误，不抛异常到 UI 层
- 服务层异常向上传播，由业务层捕获
- 所有异常记录 `logger.error(..., exc_info=True)`

## 扩展模式

### 新增创作场景（最常见）

1. **注册 Prompt 模板** → `config/prompt_config.py` 的 `_register_defaults()`：
```python
PromptTemplate(
    key="your_scene_key",
    system="你是...",
    user_template="请根据 {param1} 和 {param2} ...",
    description="��景描述",
)
```

2. **创建业务处理器** → `business/your_scene/your_handler.py`，继承 `BaseHandler`，实现：
   - `scene` 属性（唯一标识符）
   - `validate(request)` 参数校验
   - `handle(request) -> CreationResult` 同步完整调用
   - `stream_handle(request) -> Iterator[str]` 流式调用

3. **创建 UI 页面** → `ui/pages/your_page.py`，使用可复用组件：
   - `build_model_selector()` 模型下拉框
   - `build_output_box()` 输出框
   - `build_status_bar()` token 统计栏
   - 回调函数只做参数收集 + 调用 handler，不含业务逻辑

4. **挂载页面** → `app.py` 的 `build_app()` 中调用 `build_your_page()`

### 新增 AI 模型

只需编辑 `config/model_config.py`，在 `_register_defaults()` 中添加：
```python
ModelProfile(
    model_id="actual-api-model-id",
    display_name="UI 展示名",
    provider="openai",  # 或 anthropic / custom
    max_tokens=4096,
    supports_vision=False,
    description="模型描述",
)
```

### 新增服务商

1. 继承 `BaseLLMService`，实现 `complete` / `stream` / `async_complete` / `async_stream`
2. 在 `ServiceFactory._bootstrap()` 中注册：`cls._registry["provider_name"] = YourService`
3. 在 `ModelConfig` 对应模型的 `provider` 字段填入 `"provider_name"`

## 关键单例与工厂

| 对象 | 获取方式 | 说明 |
|------|---------|------|
| 全局配置 | `from config.settings import settings` | 单例 |
| 模型注册表 | `from config.model_config import model_config` | 单例 |
| Prompt 注册表 | `from config.prompt_config import prompt_config` | 单例 |
| LLM 服务 | `ServiceFactory.get("openai")` 或 `ServiceFactory.get_by_model_id(model_id)` | 懒加载单例池 |
| Logger | `get_logger(__name__)` | 按模块名缓存 |

## 文件输出规范

生成内容保存使用 `FileUtils.make_output_path()`：
```python
path = FileUtils.make_output_path(
    settings.output_dir,
    category="scene_name",   # 对应 outputs/ 下的子目录
    suffix=".md",
    prefix="topic_prefix_",
)
FileUtils.write_text(path, content)
```

## 常见反模式（禁止）

```python
# ❌ UI 层直接调用 openai
import openai
client = openai.OpenAI(...)

# ❌ 业务层硬编码模型名
model_id = "gpt-4o"  # 应从 model_config 或 request 中获取

# ❌ 跨层调用（业务层调用 UI 组件）
import gradio as gr  # 在 business/ 中禁止

# ❌ 配置硬编码
output_dir = "./outputs"  # 应用 settings.output_dir

# ❌ 使用 print 调试
print("debug info")  # 改用 logger.debug(...)
```

## 参考文件

- 详细项目架构说明：`README.md`
- 环境变量说明：`.env.example`
