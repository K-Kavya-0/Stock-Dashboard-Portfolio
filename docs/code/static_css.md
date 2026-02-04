# 🎨 Design System Documentation (`index.css`)

FinWiz uses a custom-built **Elite Professional** light theme. It focuses on clarity, high contrast, and subtle depth.

## 🌈 The Palette (CSS Variables)

We use a variables-first approach to ensure consistency across the entire app.
- **`--primary` (#2563eb)**: Royal Blue for action buttons and main highlights.
- **`--success` (#10b981)**: Emerald Green for gains and Buy signals.
- **`--danger` (#ef4444)**: Crimson Red for losses and Sell signals.
- **`--bg-body` (#f8fafc)**: A very light slate that prevents eye strain compared to pure white.

## ✨ Key Design Patterns

### 1. Card System (`.card`)
Our main layout unit.
- **Border**: Subtle `1px solid #e2e8f0`.
- **Radius**: `16px` for a modern, friendly feel.
- **Hover**: Subtle lift animation using `transform: translateY(-2px)` and a deeper shadow.

### 2. Glassmorphism
Used for tooltips and the login card.
- **`backdrop-filter: blur(10px)`**: Makes the background behind the element blurry, creating a "frosted glass" look popular in premium Fintech apps.

### 3. Typography
- **Font**: "Inter" (San-serif).
- **Weights**: Bold (700-800) for headers to create strong visual hierarchy.

### 4. Responsiveness
The layout uses a flexible **Grid System** (`.grid-2`) that side-by-side elements on desktop and stacks them on smaller screens.
