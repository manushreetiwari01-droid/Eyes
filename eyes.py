import os
import pygame
import cv2
import numpy as np

# ---------------- SETTINGS ----------------
IMAGE = "love.jpeg"          # Jo bhi photo save karogi wahi load hogi
COLS = 210                   # Detail ke liye columns
FONT_SIZE = 10
USE_COLOR = True
BG = (6, 7, 16)
MONO_FG = (245, 228, 205)
INTRO = 4.0
FPS = 30
ROTATE_90 = 0                # 0 = as-is, 1 = 90° CW, 2 = 180°, 3 = 90° CCW
FILL_SCREEN_GRID = True      # True = wide photo (jaise mummy ki) bhi poori screen ASCII se bharegi
RAMP = " .,:;i1tfLCG08@#"
# ------------------------------------------


def resolve_image_path(path):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        path if os.path.isabs(path) else os.path.join(base_dir, path),
        os.path.join(base_dir, "love.jpeg"),
        os.path.join(base_dir, "love.jpg"),
        os.path.join(base_dir, "love.png"),
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    raise FileNotFoundError(f"'{path}' nahi mila folder mein: {base_dir}")


def sharpen_np(arr, amount=0.85):
    pad = np.pad(arr, ((1, 1), (1, 1), (0, 0)), mode="edge")
    blur = (
        pad[:-2, :-2] + pad[:-2, 1:-1] + pad[:-2, 2:]
        + pad[1:-1, :-2] + pad[1:-1, 1:-1] + pad[1:-1, 2:]
        + pad[2:, :-2] + pad[2:, 1:-1] + pad[2:, 2:]
    ) / 9.0
    return np.clip(arr + amount * (arr - blur), 0.0, 255.0)


def load_ascii_data(path, step_x, step_y, target_ratio=None):
    img_path = resolve_image_path(path)
    img = cv2.imread(img_path)
    if img is None:
        raise ValueError(f"Image open nahi ho pa rahi: {img_path}")

    for _ in range(ROTATE_90 % 4):
        img = cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE)

    h, w = img.shape[:2]
    img_ratio = h / max(w, 1)

    # Agar photo bahut wide hai (jaise mummy wali strip), toh canvas ratio ko screen ke kareeb rakho
    if FILL_SCREEN_GRID and target_ratio is not None:
        ratio = max(img_ratio, target_ratio * 0.72)
    else:
        ratio = img_ratio

    rows = max(40, int(COLS * ratio * (step_x / max(step_y, 1))))
    small_bgr = cv2.resize(img, (COLS, rows), interpolation=cv2.INTER_AREA)

    rgb = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2RGB).astype(np.float32)
    rgb = sharpen_np(rgb, amount=0.85)

    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    lo, hi = np.percentile(lum, 2), np.percentile(lum, 99)
    rgb = np.clip((rgb - lo) * (255.0 / max(hi - lo, 1.0)), 0.0, 255.0)

    rgb_norm = np.power(rgb / 255.0, 0.80)
    gray_norm = (
        0.299 * rgb_norm[:, :, 0]
        + 0.587 * rgb_norm[:, :, 1]
        + 0.114 * rgb_norm[:, :, 2]
    )[:, :, None]
    rgb_norm = np.clip(gray_norm + (rgb_norm - gray_norm) * 1.15, 0.0, 1.0)

    colors = (rgb_norm * 255.0).astype(np.uint8)
    lum_norm = np.clip(
        0.299 * rgb_norm[:, :, 0]
        + 0.587 * rgb_norm[:, :, 1]
        + 0.114 * rgb_norm[:, :, 2],
        0.0,
        1.0,
    )
    grid = (lum_norm * (len(RAMP) - 1)).astype(np.int32)
    return grid, colors


def main():
    pygame.init()
    font = pygame.font.SysFont("consolas,couriernew,dejavusansmono", FONT_SIZE, bold=True)
    cw, ch = font.size("M")
    step_x = max(1, cw)
    step_y = max(1, int(ch * 0.92))

    info = pygame.display.Info()
    max_w = max(600, info.current_w - 100)
    max_h = max(450, info.current_h - 120)
    screen_ratio = max_h / max(max_w, 1)

    grid, colors = load_ascii_data(IMAGE, step_x, step_y, target_ratio=screen_ratio)
    rows, cols = grid.shape
    canvas_w, canvas_h = cols * step_x, rows * step_y

    init_scale = min(max_w / canvas_w, max_h / canvas_h, 1.0)
    win_w, win_h = int(canvas_w * init_scale), int(canvas_h * init_scale)

    screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
    pygame.display.set_caption("HD ASCII Eyes — F: Fullscreen | C: Color | R: Replay | S: Save")

    canvas = pygame.Surface((canvas_w, canvas_h)).convert()
    canvas.fill(BG)

    rng = np.random.default_rng(7)
    appear = rng.random((rows, cols)).ravel()
    order = np.argsort(appear)
    appear_sorted = appear[order]

    glyph_cache = {}
    use_color = USE_COLOR
    drawn = 0
    instant = False
    dirty = True
    fullscreen = False
    start = pygame.time.get_ticks()
    clock = pygame.time.Clock()
    running = True

    def reset_animation(show_all=False):
        nonlocal drawn, instant, dirty, start
        canvas.fill(BG)
        drawn = 0
        instant = show_all
        dirty = True
        start = pygame.time.get_ticks()

    while running:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                running = False
            elif e.type == pygame.VIDEORESIZE and not fullscreen:
                win_w, win_h = max(400, e.w), max(250, e.h)
                screen = pygame.display.set_mode((win_w, win_h), pygame.RESIZABLE)
                dirty = True
            elif e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    running = False
                elif e.key == pygame.K_f:
                    fullscreen = not fullscreen
                    screen = pygame.display.set_mode(
                        (0, 0) if fullscreen else (win_w, win_h),
                        pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE,
                    )
                    dirty = True
                elif e.key == pygame.K_r:
                    reset_animation(show_all=False)
                elif e.key == pygame.K_SPACE:
                    instant = True
                elif e.key == pygame.K_c:
                    use_color = not use_color
                    glyph_cache.clear()
                    reset_animation(show_all=True)
                elif e.key == pygame.K_s:
                    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ascii_output.png")
                    pygame.image.save(canvas, out)
                    print(f"Saved: {out}")

        reveal = 1.0 if instant else min(1.0, (pygame.time.get_ticks() - start) / 1000.0 / INTRO)
        target = int(np.searchsorted(appear_sorted, reveal, side="right"))

        if target > drawn:
            for idx in order[drawn:target]:
                r, c = divmod(int(idx), cols)
                ch_idx = int(grid[r, c])
                if ch_idx == 0:
                    continue
                if use_color:
                    rv, gv, bv = colors[r, c]
                    col = (int(rv) & 0xFC, int(gv) & 0xFC, int(bv) & 0xFC)
                else:
                    col = MONO_FG

                key = (ch_idx, col)
                glyph = glyph_cache.get(key)
                if glyph is None:
                    glyph = font.render(RAMP[ch_idx], True, col)
                    glyph_cache[key] = glyph
                canvas.blit(glyph, (c * step_x, r * step_y))
            drawn = target
            dirty = True

        if dirty:
            cur_w, cur_h = screen.get_size()
            scale = min(cur_w / canvas_w, cur_h / canvas_h)
            draw_w = max(1, int(canvas_w * scale))
            draw_h = max(1, int(canvas_h * scale))
            scaled = pygame.transform.smoothscale(canvas, (draw_w, draw_h))
            screen.fill(BG)
            screen.blit(scaled, ((cur_w - draw_w) // 2, (cur_h - draw_h) // 2))
            pygame.display.flip()
            dirty = False

        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
5
