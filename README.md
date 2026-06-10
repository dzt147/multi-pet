# Multi-Pet

自研 Windows 桌面像素宠物程序，完全开源。

## 特性

- **多实例隔离** — 同时生成 N 只独立宠物，各自拥有位置、大小、动画状态，可单独关闭
- **透明置顶** — 无边框透明窗口，始终置顶，不抢占焦点，不遮挡桌面操作
- **精灵动画** — 支持 idle / 行走 / 跳跃 / 挥手 / 失落 / 等待 / 审查等 9 种动画状态
- **全局快捷键** — 方向键移动、Space 跳跃、W/E/Q/R 动作切换
- **自动 AI** — 闲置时随机行走、停顿、小动作，碰屏幕边缘自动折返
- **鼠标交互** — 拖拽位移、点击选中、滚轮缩放
- **素材兼容** — 兼容 CodeX 的 `pet.json` + spritesheet（PNG / WebP）格式
- **画廊预览** — 可视化选宠界面，实时预览动画，滚轮缩放
- **内置说明书** — 画廊左侧栏内置完整操作指南
- **外置配置** — JSON 配置文件，手动编辑即时生效
- **低资源** — 闲置 CPU 占用极低，内存控制在几十 MB

## 快速开始

### 直接运行

```bash
pip install PySide6 Pillow
python main.py
```

### 打包为单文件 exe

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name multi-pet main.py
# dist/multi-pet.exe 即为独立可执行文件
```

将 `multi-pet.exe` 放到任意目录，同级创建 `my-pet/` 放入宠物素材，双击运行即可。

## 使用方式

### 键盘操作

| 按键 | 功能 |
|------|------|
| `←` `→` | 左右移动焦点宠物 |
| `Space` | 跳跃（空中可二段跳） |
| `W` | 挥手动画 |
| `E` | 失败 / 失落动画 |
| `Q` | 等待动画 |
| `R` | 审查动画 |
| `Enter` | 打开画廊 / 生成当前选中宠物 |
| `Esc` | 关闭焦点宠物 / 关闭画廊退出 |

### 鼠标操作

| 操作 | 效果 |
|------|------|
| 左键点击宠物 | 切换操作焦点 |
| 左键拖拽宠物 | 移动到桌面任意位置 |
| 滚轮（焦点宠物） | 放大 / 缩小 |
| 预览区滚轮 | 调整新生成宠物的默认大小 |

### 自动行为

闲置数秒后宠物会自动随机行走、停顿发呆、触发跳跃或挥手等小动作，碰到屏幕边缘自动折返。可在 `config.json` 中关闭。

## 自定义宠物

将宠物素材放入 `my-pet/` 目录即可自动识别：

```
my-pet/
└── 你的宠物名/
    ├── pet.json           ← 动画配置文件
    └── spritesheet.webp   ← 精灵图集（也支持 .png）
```

### pet.json 格式

```json
{
  "schema_version": "codexpet.v1",
  "name": "宠物名称",
  "description": "宠物描述",
  "author": "作者",
  "atlas": {
    "width": 1536,
    "height": 1872,
    "columns": 8,
    "rows": 9,
    "cell_width": 192,
    "cell_height": 208
  },
  "states": [
    { "name": "idle",          "row": 0, "frames": 6 },
    { "name": "running-right", "row": 1, "frames": 8 },
    { "name": "running-left",  "row": 2, "frames": 8 },
    { "name": "waving",        "row": 3, "frames": 4 },
    { "name": "jumping",       "row": 4, "frames": 5 },
    { "name": "failed",        "row": 5, "frames": 8 },
    { "name": "waiting",       "row": 6, "frames": 6 },
    { "name": "running",       "row": 7, "frames": 6 },
    { "name": "review",        "row": 8, "frames": 6 }
  ]
}
```

### 动画状态行（标准 9 行，可自定义）

| 行 | 状态名 | 说明 |
|----|--------|------|
| 0 | `idle` | 待机呼吸 |
| 1 | `running-right` | 向右奔跑 |
| 2 | `running-left` | 向左奔跑 |
| 3 | `waving` | 挥手 |
| 4 | `jumping` | 跳跃 |
| 5 | `failed` | 失败/失落 |
| 6 | `waiting` | 等待中 |
| 7 | `running` | 奔跑（通用） |
| 8 | `review` | 审查中 |

### 精灵图规格

- 标准尺寸：1536 × 1872 像素
- 网格：8 列 × 9 行，每格 192 × 208 像素
- 格式：WebP（推荐）或 PNG，需包含透明通道
- 每行动画帧从左到右排列

## 配置文件

首次运行后在程序目录生成 `config.json`：

```json
{
  "default_scale": 1.0,
  "animation_speed": 100,
  "walk_speed": 5,
  "always_on_top": true,
  "auto_behavior": true
}
```

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `default_scale` | float | 1.0 | 默认缩放倍率 (0.2 ~ 5.0) |
| `animation_speed` | int | 100 | 帧间隔毫秒，数值越小动画越快 |
| `walk_speed` | int | 5 | 行走速度，每次位移像素数 |
| `always_on_top` | bool | true | 宠物窗口是否始终置顶 |
| `auto_behavior` | bool | true | 是否启用自动 AI 行为 |

修改后重启程序生效。

## 项目结构

```
multi_pet/
├── main.py                  # 程序入口
├── requirements.txt         # Python 依赖
├── config.json              # 用户配置（首次运行生成）
├── src/
│   ├── app.py               # 应用主控，模块串联 + 信号路由
│   ├── pet_window.py        # 透明置顶宠物窗口，渲染 + 拖拽 + 缩放
│   ├── pet_engine.py        # 动画状态机，帧推进 + 状态切换
│   ├── pet_manager.py       # 多实例管理，创建/销毁/焦点切换
│   ├── sprite_renderer.py   # 精灵图切帧 + 缓存 + 缩放
│   ├── asset_loader.py      # 素材扫描 + 校验
│   ├── input_handler.py     # 全局快捷键
│   ├── ai_behavior.py       # 自动随机行为
│   ├── config_manager.py    # 配置读写
│   ├── preview_window.py    # 画廊 + 内置说明书
│   └── utils.py             # 屏幕几何工具
├── builtin_pets/            # 内置宠物素材
│   └── default/
└── my-pet/                  # 用户自定义宠物目录
```

## 构建要求

- Python >= 3.10
- PySide6 >= 6.6.0
- Pillow >= 10.0.0
- Windows 10 / 11

## 致谢

- [CodeX-Pet by Atnil](https://www.52pojie.cn/thread-2108614-1-1.html) — 灵感来源
- [Petdex](https://github.com/crafter-station/petdex) — 社区宠物画廊
- [CodexPetDesk](https://github.com/fangbm/CodexPetDesk) — 跨平台桌宠壳参考

## 许可

MIT License
