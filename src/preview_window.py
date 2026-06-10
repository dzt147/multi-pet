"""Preview window: pet gallery/selector dialog with built-in manual."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QStackedWidget,
    QLabel, QPushButton, QSplitter, QGroupBox, QWidget, QTextEdit,
)
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QPixmap, QWheelEvent

from src.asset_loader import PetAsset, AssetLoader
from src.sprite_renderer import SpriteRenderer
from src.pet_engine import STATE_IDLE


# ─── Manual / instructions text ────────────────────────────────

MANUAL_TEXT = """
<h2>🐾 Multi-Pet 使用说明</h2>

<h3>🎮 键盘操作</h3>
<table>
<tr><td><b>← →</b></td><td>左右移动当前选中的宠物</td></tr>
<tr><td><b>Space</b></td><td>跳跃（空中可二段跳）</td></tr>
<tr><td><b>W</b></td><td>挥手动画</td></tr>
<tr><td><b>E</b></td><td>失败 / 失落动画</td></tr>
<tr><td><b>Q</b></td><td>等待动画</td></tr>
<tr><td><b>R</b></td><td>审查动画</td></tr>
<tr><td><b>Enter</b></td><td>生成当前选中的宠物（可重复生成多只）</td></tr>
<tr><td><b>Esc</b></td><td>关闭当前焦点宠物 / 关闭画廊退出程序</td></tr>
</table>

<h3>🖱 鼠标操作</h3>
<table>
<tr><td><b>左键点击</b></td><td>选中宠物（后续快捷键只作用于该宠物）</td></tr>
<tr><td><b>左键拖拽</b></td><td>将宠物拖动到桌面任意位置</td></tr>
<tr><td><b>滚轮</b></td><td>放大 / 缩小当前焦点宠物</td></tr>
<tr><td><b>预览区滚轮</b></td><td>调整新生成宠物的默认大小</td></tr>
</table>

<h3>🤖 自动行为</h3>
<p>闲置数秒后，宠物会自动：</p>
<ul>
<li>随机左右行走</li>
<li>偶尔停顿发呆</li>
<li>随机触发跳跃 / 挥手等小动作</li>
<li>碰到屏幕边缘自动折返</li>
</ul>

<h3>📁 自定义宠物</h3>
<p>将宠物素材放入 <code>my-pet/</code> 目录即可自动识别：</p>
<pre>my-pet/
└── 你的宠物名/
    ├── pet.json      ← 动画配置
    └── spritesheet.png / .webp  ← 精灵图</pre>
<p>支持 PNG（透明通道）和 WebP 格式。</p>

<h3>⚙ 配置文件</h3>
<p>程序根目录下的 <code>config.json</code> 可手动编辑：</p>
<pre>{
  "default_scale": 1.0,
  "animation_speed": 100,
  "walk_speed": 5,
  "always_on_top": true,
  "auto_behavior": true
}</pre>

<h3>💡 小技巧</h3>
<ul>
<li>可同时生成多只不同宠物，各自独立运行</li>
<li>生成宠物后可关闭画廊继续操控桌面上的宠物</li>
<li>按 Ctrl+滚轮在预览区可更精细地调整缩放倍率</li>
<li>宠物窗口始终置顶，不会遮挡任务栏图标点击</li>
</ul>
"""


class PreviewWindow(QDialog):
    """Dialog for browsing and selecting pets to spawn."""

    pet_selected = Signal(PetAsset, float)  # asset, scale

    # Special list index for the manual page
    MANUAL_INDEX = 0
    FIRST_PET_INDEX = 1

    def __init__(self, assets: list[PetAsset], default_scale: float = 1.0):
        super().__init__()
        self._assets = assets
        self._scale = default_scale
        self._current_asset: PetAsset | None = None
        self._sprite: SpriteRenderer | None = None
        self._preview_frame = 0
        self._preview_timer = QTimer()
        self._preview_timer.timeout.connect(self._advance_preview)
        self._is_manual = True  # True when "使用说明" is selected

        self._setup_ui()

        # Default: select the first pet (skip manual)
        if assets:
            self._asset_list.setCurrentRow(self.FIRST_PET_INDEX)

    def _setup_ui(self):
        """Build the preview dialog UI."""
        self.setWindowTitle("Multi-Pet — 宠物画廊")
        self.setMinimumSize(680, 520)
        self.resize(800, 560)

        layout = QVBoxLayout(self)

        # Splitter: left=asset list, right=stacked content
        splitter = QSplitter(Qt.Horizontal)

        # ── Left: asset list ──
        self._asset_list = QListWidget()

        # Manual entry first
        self._asset_list.addItem("📖  使用说明")

        # Pet entries
        for asset in self._assets:
            self._asset_list.addItem(f"{asset.display_name}\n  by {asset.author}")

        self._asset_list.currentRowChanged.connect(self._on_selection_changed)
        splitter.addWidget(self._asset_list)

        # ── Right: stacked widget (manual page / pet preview page) ──
        self._stack = QStackedWidget()

        # Page 0: Manual
        self._manual_page = QTextEdit()
        self._manual_page.setReadOnly(True)
        self._manual_page.setHtml(MANUAL_TEXT)
        self._manual_page.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e2e;
                color: #cdd6f4;
                border: 1px solid #45475a;
                border-radius: 8px;
                padding: 12px;
                font-size: 13px;
            }
        """)
        self._stack.addWidget(self._manual_page)  # index 0

        # Page 1: Pet preview
        pet_page = QWidget()
        pet_layout = QVBoxLayout()

        info_group = QGroupBox("宠物信息")
        info_layout = QVBoxLayout()
        self._info_name = QLabel()
        self._info_author = QLabel()
        self._info_desc = QLabel()
        self._info_desc.setWordWrap(True)
        self._info_states = QLabel()
        info_layout.addWidget(self._info_name)
        info_layout.addWidget(self._info_author)
        info_layout.addWidget(self._info_desc)
        info_layout.addWidget(self._info_states)
        info_group.setLayout(info_layout)
        pet_layout.addWidget(info_group)

        preview_group = QGroupBox("预览 (滚轮缩放)")
        preview_inner = QVBoxLayout()
        self._preview_label = QLabel()
        self._preview_label.setAlignment(Qt.AlignCenter)
        self._preview_label.setMinimumSize(200, 200)
        self._preview_label.setStyleSheet("background-color: #2d2d2d; border-radius: 8px;")
        self._preview_label.setMouseTracking(True)
        preview_inner.addWidget(self._preview_label)

        self._scale_label = QLabel(f"缩放: {self._scale:.1f}x")
        self._scale_label.setAlignment(Qt.AlignCenter)
        preview_inner.addWidget(self._scale_label)
        preview_group.setLayout(preview_inner)
        pet_layout.addWidget(preview_group)

        pet_page.setLayout(pet_layout)
        self._stack.addWidget(pet_page)  # index 1

        # Buttons
        btn_layout = QHBoxLayout()
        self._spawn_btn = QPushButton("生成宠物 (Enter)")
        self._spawn_btn.clicked.connect(self._on_spawn)
        self._spawn_btn.setMinimumHeight(36)
        close_btn = QPushButton("关闭画廊 (Esc)")
        close_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self._spawn_btn)
        btn_layout.addWidget(close_btn)

        # Right container
        right_container = QWidget()
        right_layout = QVBoxLayout()
        right_layout.addWidget(self._stack)
        right_layout.addLayout(btn_layout)
        right_container.setLayout(right_layout)

        splitter.addWidget(right_container)
        splitter.setSizes([220, 550])
        layout.addWidget(splitter)

    # ─── Selection ──────────────────────────────────────────

    def _on_selection_changed(self, index: int):
        """Handle list selection: manual (0) or pet (>= 1)."""
        if index == self.MANUAL_INDEX:
            self._show_manual()
        elif self.FIRST_PET_INDEX <= index < self.FIRST_PET_INDEX + len(self._assets):
            self._show_pet(index - self.FIRST_PET_INDEX)
        else:
            return  # out of range

    def _show_manual(self):
        """Show the manual page."""
        self._is_manual = True
        self._current_asset = None
        self._sprite = None
        self._preview_timer.stop()
        self._stack.setCurrentIndex(0)
        self._spawn_btn.setEnabled(False)

    def _show_pet(self, asset_index: int):
        """Show preview for a specific pet asset."""
        self._is_manual = False
        self._current_asset = self._assets[asset_index]
        self._sprite = SpriteRenderer(self._current_asset)
        self._preview_frame = 0
        self._stack.setCurrentIndex(1)
        self._spawn_btn.setEnabled(True)

        # Update info
        self._info_name.setText(f"名称: {self._current_asset.display_name}")
        self._info_author.setText(f"作者: {self._current_asset.author}")
        self._info_desc.setText(f"描述: {self._current_asset.description}")
        state_names = [s.name for s in self._current_asset.states]
        self._info_states.setText(f"动画状态: {', '.join(state_names)}")

        # Start preview animation
        self._preview_timer.start(120)
        self._update_preview()

    # ─── Preview ────────────────────────────────────────────

    def _update_preview(self):
        """Render current preview frame."""
        if not self._sprite:
            return
        pixmap = self._sprite.scaled_frame(STATE_IDLE, self._preview_frame, self._scale)
        if not pixmap.isNull():
            if pixmap.width() < 100:
                pixmap = pixmap.scaled(
                    pixmap.width() * 2, pixmap.height() * 2,
                    Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            self._preview_label.setPixmap(pixmap)
        self._scale_label.setText(f"缩放: {self._scale:.1f}x")

    def _advance_preview(self):
        """Advance preview animation frame."""
        if not self._sprite:
            return
        total = self._sprite.frame_count(STATE_IDLE)
        if total > 0:
            self._preview_frame = (self._preview_frame + 1) % total
            self._update_preview()

    # ─── Zoom ───────────────────────────────────────────────

    def wheelEvent(self, event: QWheelEvent):
        """Scroll to zoom preview (only when on pet page)."""
        if self._is_manual:
            return  # Manual page: scroll normally
        delta = event.angleDelta().y()
        if delta > 0:
            self._scale = min(5.0, self._scale * 1.1)
        else:
            self._scale = max(0.2, self._scale / 1.1)
        self._update_preview()

    # ─── Spawn ──────────────────────────────────────────────

    def _on_spawn(self):
        """Emit selected signal — dialog stays open for multiple spawns."""
        if self._is_manual or not self._current_asset:
            return
        self.pet_selected.emit(self._current_asset, self._scale)

    def keyPressEvent(self, event):
        """Handle keyboard shortcuts."""
        if event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            self._on_spawn()
        elif event.key() == Qt.Key_Escape:
            self.reject()
        else:
            super().keyPressEvent(event)

    def closeEvent(self, event):
        """Clean up preview timer."""
        self._preview_timer.stop()
        super().closeEvent(event)
