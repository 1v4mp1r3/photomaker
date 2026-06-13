from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path
from typing import TypeAlias

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps, ImageStat

from photomaker.assets import choose_image, list_images
from photomaker.config import AppConfig


Region: TypeAlias = tuple[int, int, int, int]



@dataclass(frozen=True)
class ProcessOptions:
    split_screen: bool = True
    smooth_transition: bool = False
    transition_effect: str = "pixelate"
    transition_shape: str = "dynamic"
    transition_intensity: float = 1.0
    edge_processing: bool = False
    edge_effect: str = "pixelate"
    edge_shape: str = "dynamic"
    edge_intensity: float = 1.0
    color_loss: bool = False
    stickers: bool = True
    sticker_outline: bool = True
    effects: bool = True
    particles: bool = False
    seed: int | None = None


class PhotoPipeline:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def process(
        self,
        input_path: Path,
        output_path: Path,
        options: ProcessOptions | None = None,
    ) -> Path:
        image = ImageOps.exif_transpose(Image.open(input_path)).convert("RGB")
        image = self.process_image(image, options)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        quality = int(self.config.output.get("jpeg_quality", 95))
        image.save(output_path, quality=quality)
        return output_path

    def process_image(
        self,
        image: Image.Image,
        options: ProcessOptions | None = None,
    ) -> Image.Image:
        options = options or ProcessOptions()
        rng = random.Random(options.seed)

        image = ImageOps.exif_transpose(image).convert("RGB")
        image = self._apply_base_style(image)
        image = self._apply_auto_color_grade(image)
        if options.color_loss:
            image = self._apply_color_loss(image, rng)

        sticker_region: Region | None = (0, 0, image.width, image.height)
        if options.split_screen:
            image, sticker_region = self._apply_split_screen(image, rng, options)
        if options.edge_processing:
            image = self._apply_edge_processing(
                image,
                rng,
                options.edge_effect,
                options.edge_shape,
                options.edge_intensity,
            )
        if options.particles:
            image = self._apply_particles(image, rng)
        if options.effects:
            image = self._apply_random_effects(image, rng)
        if options.stickers:
            image = self._apply_sticker(
                image,
                options.sticker_outline,
                rng,
                sticker_region,
            )
        image = self._apply_final_look(image, rng)
        return image

    def _apply_base_style(self, image: Image.Image) -> Image.Image:
        style = self.config.style
        image = ImageEnhance.Brightness(image).enhance(float(style.get("brightness", 1.0)))
        image = ImageEnhance.Contrast(image).enhance(float(style.get("contrast", 1.0)))
        image = ImageEnhance.Color(image).enhance(float(style.get("saturation", 1.0)))
        image = ImageEnhance.Sharpness(image).enhance(float(style.get("sharpness", 1.0)))
        return image

    def _apply_auto_color_grade(self, image: Image.Image) -> Image.Image:
        style = self.config.style
        if not style.get("auto_color_grade", True):
            return image

        targets = self._dataset_after_stats()
        if targets is None:
            return image

        strength = float(style.get("grade_strength", 0.30))
        source = ImageStat.Stat(image.resize((64, 64))).mean
        multipliers = []
        for source_value, target_value in zip(source, targets):
            safe_source = max(source_value, 1.0)
            raw = target_value / safe_source
            multipliers.append(1.0 + ((raw - 1.0) * strength))

        r, g, b = image.split()
        channels = [
            r.point(lambda value: self._clamp(value * multipliers[0])),
            g.point(lambda value: self._clamp(value * multipliers[1])),
            b.point(lambda value: self._clamp(value * multipliers[2])),
        ]
        graded = Image.merge("RGB", channels)
        return ImageEnhance.Color(graded).enhance(1.04)

    def _dataset_after_stats(self) -> tuple[float, float, float] | None:
        datasets_dir = self.config.asset_dir("datasets_dir")
        after_images = list_images(datasets_dir / "example_style" / "after")
        if not after_images:
            after_images = list_images(datasets_dir)
        if not after_images:
            return None

        totals = [0.0, 0.0, 0.0]
        count = 0
        for path in after_images[:16]:
            try:
                sample = Image.open(path).convert("RGB").resize((64, 64))
            except OSError:
                continue
            mean = ImageStat.Stat(sample).mean
            totals[0] += mean[0]
            totals[1] += mean[1]
            totals[2] += mean[2]
            count += 1

        if count == 0:
            return None
        return (totals[0] / count, totals[1] / count, totals[2] / count)

    def _apply_split_screen(
        self,
        image: Image.Image,
        rng: random.Random,
        options: ProcessOptions,
    ) -> tuple[Image.Image, Region | None]:
        settings = self.config.split_screen
        if not settings.get("enabled", False):
            return image, (0, 0, image.width, image.height)

        pics = list_images(self.config.asset_dir("pics_dir"))
        pic = rng.choice(pics) if pics else None
        if pic is None:
            return image, None

        ratio = float(settings.get("ratio", 0.70))
        split_x = int(image.width * ratio)
        right_width = max(1, image.width - split_x)

        source_panel = image.resize((split_x, image.height), Image.Resampling.LANCZOS)
        overlay = Image.open(pic).convert("RGB").resize((right_width, image.height), Image.Resampling.LANCZOS)
        overlay = self._stylize_side_pic(overlay, rng)
        composed = Image.new("RGB", image.size)
        composed.paste(source_panel, (0, 0))
        composed.paste(overlay, (split_x, 0))
        if options.smooth_transition:
            composed = self._apply_transition(
                composed,
                split_x,
                rng,
                options.transition_effect,
                options.transition_shape,
                options.transition_intensity,
            )
        return composed, (0, 0, split_x, image.height)

    def _apply_transition(
        self,
        image: Image.Image,
        split_x: int,
        rng: random.Random,
        effect: str,
        shape: str,
        intensity: float,
    ) -> Image.Image:
        intensity = max(0.0, min(1.0, intensity))
        if intensity <= 0:
            return image

        width = max(8, int((image.width // 12) * (0.45 + intensity)))
        left = max(0, split_x - width // 2)
        right = min(image.width, split_x + width // 2)
        band = image.crop((left, 0, right, image.height))

        treated = self._apply_glitch_effect(band, rng, effect, intensity)

        mask = self._scale_mask(self._transition_mask(band.size, rng, shape), intensity)
        composed = image.copy()
        composed.paste(treated, (left, 0), mask)
        return composed

    def _apply_edge_processing(
        self,
        image: Image.Image,
        rng: random.Random,
        effect: str,
        shape: str,
        intensity: float,
    ) -> Image.Image:
        intensity = max(0.0, min(1.0, intensity))
        if intensity <= 0:
            return image

        treated = self._apply_glitch_effect(image, rng, effect, intensity)
        mask = self._scale_mask(self._edge_mask(image.size, rng, shape, intensity), intensity)
        composed = image.copy()
        composed.paste(treated, (0, 0), mask)
        return composed

    def _apply_glitch_effect(
        self,
        image: Image.Image,
        rng: random.Random,
        effect: str,
        intensity: float = 1.0,
    ) -> Image.Image:
        intensity = max(0.0, min(1.0, intensity))
        if effect == "blur":
            radius = max(1.0, (image.width / 95) * (0.35 + intensity * 1.45))
            return image.filter(ImageFilter.GaussianBlur(radius=radius))
        if effect == "pixelsort":
            return self._pixel_sort_band(image)

        min_divisor = 9 + int((1.0 - intensity) * 18)
        max_divisor = 15 + int((1.0 - intensity) * 24)
        small = (
            max(1, image.width // rng.randint(min_divisor, max_divisor)),
            max(1, image.height // rng.randint(min_divisor + 3, max_divisor + 9)),
        )
        return image.resize(small, Image.Resampling.BILINEAR).resize(image.size, Image.Resampling.NEAREST)

    def _transition_mask(self, size: tuple[int, int], rng: random.Random, shape: str) -> Image.Image:
        width, height = size
        mask = Image.new("L", size, 0)
        draw = ImageDraw.Draw(mask)
        if shape == "static":
            draw.rectangle((width // 4, 0, width * 3 // 4, height), fill=210)
            return mask.filter(ImageFilter.GaussianBlur(radius=max(2, width // 16)))

        points_left: list[tuple[int, int]] = []
        points_right: list[tuple[int, int]] = []
        y = 0
        while y <= height:
            center = width // 2 + rng.randint(-max(2, width // 5), max(2, width // 5))
            half = rng.randint(max(3, width // 8), max(5, width // 2))
            points_left.append((max(0, center - half), y))
            points_right.append((min(width, center + half), y))
            y += rng.randint(max(12, height // 24), max(18, height // 11))
        polygon = points_left + list(reversed(points_right))
        draw.polygon(polygon, fill=225)
        return mask.filter(ImageFilter.GaussianBlur(radius=max(2, width // 18)))

    def _edge_mask(
        self,
        size: tuple[int, int],
        rng: random.Random,
        shape: str,
        intensity: float,
    ) -> Image.Image:
        width, height = size
        mask = Image.new("L", size, 0)
        draw = ImageDraw.Draw(mask)
        edge = max(8, int((min(width, height) // 10) * (0.45 + intensity)))

        if shape == "static":
            draw.rectangle((0, 0, width, height), fill=220)
            draw.rectangle((edge, edge, width - edge, height - edge), fill=0)
            return mask.filter(ImageFilter.GaussianBlur(radius=max(2, edge // 8)))

        step = max(12, min(width, height) // 26)
        left_points: list[tuple[int, int]] = [(0, 0)]
        y = 0
        while y <= height:
            left_points.append((rng.randint(edge // 3, edge + edge // 2), y))
            y += rng.randint(step, step * 2)
        left_points.extend([(0, height), (0, 0)])
        draw.polygon(left_points, fill=220)

        right_points: list[tuple[int, int]] = [(width, 0)]
        y = 0
        while y <= height:
            right_points.append((width - rng.randint(edge // 3, edge + edge // 2), y))
            y += rng.randint(step, step * 2)
        right_points.extend([(width, height), (width, 0)])
        draw.polygon(right_points, fill=220)

        top_points: list[tuple[int, int]] = [(0, 0)]
        x = 0
        while x <= width:
            top_points.append((x, rng.randint(edge // 3, edge + edge // 2)))
            x += rng.randint(step, step * 2)
        top_points.extend([(width, 0), (0, 0)])
        draw.polygon(top_points, fill=220)

        bottom_points: list[tuple[int, int]] = [(0, height)]
        x = 0
        while x <= width:
            bottom_points.append((x, height - rng.randint(edge // 3, edge + edge // 2)))
            x += rng.randint(step, step * 2)
        bottom_points.extend([(width, height), (0, height)])
        draw.polygon(bottom_points, fill=220)

        return mask.filter(ImageFilter.GaussianBlur(radius=max(2, edge // 10)))

    @staticmethod
    def _scale_mask(mask: Image.Image, intensity: float) -> Image.Image:
        alpha = max(0.0, min(1.0, intensity))
        return mask.point(lambda value: int(value * alpha))

    @staticmethod
    def _pixel_sort_band(image: Image.Image) -> Image.Image:
        pixels = image.convert("RGB")
        out = Image.new("RGB", pixels.size)
        for x in range(pixels.width):
            column = [pixels.getpixel((x, y)) for y in range(pixels.height)]
            column.sort(key=lambda rgb: (rgb[0] * 0.2126) + (rgb[1] * 0.7152) + (rgb[2] * 0.0722))
            if x % 2:
                column.reverse()
            for y, value in enumerate(column):
                out.putpixel((x, y), value)
        return out

    def _stylize_side_pic(self, image: Image.Image, rng: random.Random) -> Image.Image:
        image = ImageOps.autocontrast(image.convert("RGB"))
        image = ImageEnhance.Contrast(image).enhance(rng.uniform(1.28, 1.65))
        image = ImageEnhance.Sharpness(image).enhance(1.25)

        if rng.random() < 0.65:
            gray = ImageOps.grayscale(image)
            image = Image.merge("RGB", (gray, gray, gray))
        if rng.random() < 0.70:
            small_size = (
                max(1, image.width // rng.randint(7, 13)),
                max(1, image.height // rng.randint(7, 13)),
            )
            image = image.resize(small_size, Image.Resampling.BILINEAR).resize(image.size, Image.Resampling.NEAREST)
        if rng.random() < 0.55:
            image = ImageOps.posterize(image, rng.choice([3, 4, 5]))

        texture = Image.effect_noise(image.size, rng.uniform(35, 60)).convert("L")
        texture = ImageEnhance.Contrast(texture).enhance(1.7)
        texture_rgb = Image.merge("RGB", (texture, texture, texture))
        image = Image.blend(image, ImageChops.multiply(image, texture_rgb), 0.18)
        return image

    def _apply_color_loss(self, image: Image.Image, rng: random.Random) -> Image.Image:
        image = image.convert("RGB")
        reduced = ImageEnhance.Color(image).enhance(rng.uniform(0.25, 0.55))
        reduced = ImageEnhance.Contrast(reduced).enhance(rng.uniform(0.82, 0.96))
        reduced = ImageOps.posterize(reduced, rng.choice([4, 5, 6]))
        small = (
            max(1, int(reduced.width * rng.uniform(0.42, 0.68))),
            max(1, int(reduced.height * rng.uniform(0.42, 0.68))),
        )
        reduced = reduced.resize(small, Image.Resampling.BILINEAR).resize(image.size, Image.Resampling.BILINEAR)

        noise = Image.effect_noise(image.size, rng.uniform(18, 32)).convert("L")
        noise_rgb = Image.merge("RGB", (noise, noise, noise))
        reduced = Image.blend(reduced, ImageChops.overlay(reduced, noise_rgb), 0.10)
        return reduced

    def _add_grain(self, image: Image.Image, rng: random.Random, amount: float, colored: bool = False) -> Image.Image:
        if colored:
            channels = [Image.effect_noise(image.size, rng.uniform(18, 35)).convert("L") for _ in range(3)]
            noise = Image.merge("RGB", tuple(channels))
        else:
            gray = Image.effect_noise(image.size, rng.uniform(18, 35)).convert("L")
            noise = Image.merge("RGB", (gray, gray, gray))
        return Image.blend(image, ImageChops.overlay(image, noise), max(0.0, min(0.45, amount)))

    def _apply_vignette(self, image: Image.Image, strength: float, color: tuple[int, int, int]) -> Image.Image:
        mask = Image.new("L", image.size, 0)
        inner = Image.new("L", (max(1, image.width // 2), max(1, image.height // 2)), 255)
        mask.paste(inner, (image.width // 4, image.height // 4))
        mask = mask.filter(ImageFilter.GaussianBlur(radius=max(12, image.width // 5)))
        colored = Image.new("RGB", image.size, color)
        darkened = Image.blend(image, colored, max(0.0, min(0.6, strength)))
        return Image.composite(image, darkened, mask)

    def _apply_sticker(
        self,
        image: Image.Image,
        sticker_outline: bool,
        rng: random.Random,
        target_region: Region | None,
    ) -> Image.Image:
        settings = self.config.stickers
        if not settings.get("enabled", False):
            return image
        if target_region is None:
            return image

        stickers_dir = self.config.asset_dir("stickers_dir")
        sticker_pool = list_images(stickers_dir)
        sticker_path = rng.choice(sticker_pool) if sticker_pool else None
        if sticker_path is None:
            return image

        scale = float(settings.get("scale", 0.18))
        opacity = float(settings.get("opacity", 1.0))
        region_left, region_top, region_right, region_bottom = target_region
        region_width = max(1, region_right - region_left)
        region_height = max(1, region_bottom - region_top)

        sticker_count = 1 if target_region[2] < image.width else 2
        split_enabled = target_region[2] < image.width

        canvas = image.convert("RGBA")
        margin = max(6, region_width // (28 if split_enabled else 40))
        corner_indexes = [0, 1, 2, 3]
        rng.shuffle(corner_indexes)
        for index in range(sticker_count):
            current_path = sticker_path if index == 0 else rng.choice(sticker_pool)
            random_multiplier = (
                rng.uniform(1.95, 2.45) if split_enabled else rng.uniform(1.25, 1.65)
            )
            sticker_width = max(1, int(region_width * scale * random_multiplier))
            max_size = (
                max(1, int(region_width * (0.82 if split_enabled else 0.34))),
                max(1, int(region_height * (0.42 if split_enabled else 0.28))),
            )
            sticker = self._sticker_layer(
                current_path,
                sticker_width,
                max_size,
                opacity,
                rng.uniform(-50.0, 50.0),
                sticker_outline,
            )

            corner = corner_indexes[index % len(corner_indexes)]
            min_x = region_left + margin
            max_x = max(min_x, region_right - sticker.width - margin)
            min_y = region_top + margin
            max_y = max(min_y, region_bottom - sticker.height - margin)
            if corner == 0:
                x, y = min_x, min_y
            elif corner == 1:
                x, y = max_x, min_y
            elif corner == 2:
                x, y = min_x, max_y
            else:
                x, y = max_x, max_y
            x = min(max(min_x, x + rng.randint(-margin, margin)), max_x)
            y = min(max(min_y, y + rng.randint(-margin, margin)), max_y)
            canvas.alpha_composite(sticker, (x, y))
        return canvas.convert("RGB")

    def _sticker_layer(
        self,
        sticker_path: Path,
        target_width: int,
        max_size: tuple[int, int],
        opacity: float,
        angle: float,
        show_outline: bool,
    ) -> Image.Image:
        sticker = Image.open(sticker_path).convert("RGBA")
        sticker_height = max(1, int(sticker.height * (target_width / sticker.width)))
        sticker = sticker.resize((target_width, sticker_height), Image.Resampling.LANCZOS)
        sticker.thumbnail(max_size, Image.Resampling.LANCZOS)
        sticker = self._with_opacity(sticker, opacity)

        pad = max(12, target_width // 14)
        layer = Image.new("RGBA", (sticker.width + pad * 2, sticker.height + pad * 2), (0, 0, 0, 0))
        layer.alpha_composite(sticker, (pad, pad))
        if show_outline:
            self._draw_transform_box(layer, (pad, pad, pad + sticker.width, pad + sticker.height))
        return layer.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

    def _draw_transform_box(self, canvas: Image.Image, box: Region) -> None:
        draw = ImageDraw.Draw(canvas)
        left, top, right, bottom = box
        pad = 7
        left = max(0, left - pad)
        top = max(0, top - pad)
        right = min(canvas.width - 1, right + pad)
        bottom = min(canvas.height - 1, bottom + pad)

        dash = max(5, canvas.width // 120)
        gap = max(4, dash // 2)
        color = (245, 255, 255, 190)
        self._draw_dashed_rect(draw, (left, top, right, bottom), dash, gap, color)

        handle_radius = max(4, canvas.width // 150)
        for hx, hy in ((left, (top + bottom) // 2), (right, (top + bottom) // 2)):
            draw.ellipse(
                (hx - handle_radius, hy - handle_radius, hx + handle_radius, hy + handle_radius),
                fill=(34, 206, 236, 235),
                outline=(235, 255, 255, 230),
                width=1,
            )

    @staticmethod
    def _draw_dashed_rect(
        draw: ImageDraw.ImageDraw,
        box: Region,
        dash: int,
        gap: int,
        color: tuple[int, int, int, int],
    ) -> None:
        left, top, right, bottom = box

        def dashed_line(start: tuple[int, int], end: tuple[int, int]) -> None:
            x1, y1 = start
            x2, y2 = end
            length = max(abs(x2 - x1), abs(y2 - y1))
            if length == 0:
                return
            step = dash + gap
            for offset in range(0, length, step):
                next_offset = min(offset + dash, length)
                sx = x1 + (x2 - x1) * offset // length
                sy = y1 + (y2 - y1) * offset // length
                ex = x1 + (x2 - x1) * next_offset // length
                ey = y1 + (y2 - y1) * next_offset // length
                draw.line((sx, sy, ex, ey), fill=color, width=1)

        dashed_line((left, top), (right, top))
        dashed_line((left, bottom), (right, bottom))
        dashed_line((left, top), (left, bottom))
        dashed_line((right, top), (right, bottom))

    def _apply_particles(self, image: Image.Image, rng: random.Random) -> Image.Image:
        settings = self.config.particles
        if not settings.get("enabled", False):
            return image

        particles = list_images(self.config.asset_dir("particles_dir"))
        particle_path = rng.choice(particles) if particles else None
        if particle_path is None:
            return image

        opacity = float(settings.get("opacity", 0.25))
        blend_modes = settings.get("blend_modes", ["multiply"])
        if not isinstance(blend_modes, list) or not blend_modes:
            blend_modes = ["multiply"]

        texture = ImageOps.fit(
            Image.open(particle_path).convert("RGB"),
            image.size,
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        texture = ImageOps.autocontrast(texture)
        texture = ImageEnhance.Contrast(texture).enhance(float(settings.get("contrast", 1.1)))
        blend_mode = str(rng.choice(blend_modes))
        blended = self._blend_texture(image, texture, blend_mode)
        return Image.blend(image, blended, max(0.0, min(1.0, opacity)))

    def _blend_texture(
        self,
        image: Image.Image,
        texture: Image.Image,
        blend_mode: str,
    ) -> Image.Image:
        image = image.convert("RGB")
        texture = texture.convert("RGB")

        if blend_mode == "screen":
            return ImageChops.screen(image, texture)
        if blend_mode == "overlay":
            return self._overlay_blend(image, texture)
        if blend_mode == "soft_light":
            overlay = self._overlay_blend(image, texture)
            screen = ImageChops.screen(image, texture)
            return Image.blend(screen, overlay, 0.45)
        return ImageChops.multiply(image, texture)

    @staticmethod
    def _overlay_blend(image: Image.Image, texture: Image.Image) -> Image.Image:
        multiplied = ImageChops.multiply(image, texture)
        screened = ImageChops.screen(image, texture)
        mask = texture.convert("L").point(lambda value: 255 if value >= 128 else 0)
        return Image.composite(screened, multiplied, mask)

    def _apply_random_effects(self, image: Image.Image, rng: random.Random) -> Image.Image:
        settings = self.config.raw.get("effects", {})
        if not settings.get("enabled", False):
            return image

        count = int(settings.get("count", 4))
        opacity = float(settings.get("opacity", 0.82))
        min_size = float(settings.get("min_size", 0.08))
        max_size = float(settings.get("max_size", 0.22))

        canvas = image.convert("RGBA")
        for _ in range(max(0, count)):
            width = rng.randint(
                max(12, int(image.width * min_size)),
                max(14, int(image.width * max_size)),
            )
            height = rng.randint(
                max(12, int(image.height * min_size)),
                max(14, int(image.height * max_size)),
            )
            x = rng.randint(0, max(0, image.width - width))
            y = rng.randint(0, max(0, image.height - height))
            region_box = (x, y, x + width, y + height)
            region = image.crop(region_box)
            if rng.choice(["blur", "pixelate"]) == "blur":
                effected = region.filter(ImageFilter.GaussianBlur(radius=rng.uniform(4.0, 11.0)))
            else:
                small_size = (max(1, width // rng.randint(8, 16)), max(1, height // rng.randint(8, 16)))
                effected = region.resize(small_size, Image.Resampling.BILINEAR).resize(region.size, Image.Resampling.NEAREST)

            effected = self._with_opacity(effected.convert("RGBA"), opacity)
            canvas.alpha_composite(effected, (x, y))
        return canvas.convert("RGB")

    def _apply_final_look(self, image: Image.Image, rng: random.Random) -> Image.Image:
        settings = self.config.raw.get("look", {})
        if not settings.get("enabled", True):
            return image

        image = image.convert("RGB")
        cool_tint = float(settings.get("cool_tint", 0.16))
        tint = Image.new("RGB", image.size, (154, 214, 220))
        image = Image.blend(image, tint, max(0.0, min(0.45, cool_tint)))

        bloom_amount = float(settings.get("bloom", 0.22))
        bloom = ImageEnhance.Brightness(image).enhance(1.28).filter(ImageFilter.GaussianBlur(radius=max(5, image.width // 90)))
        image = Image.blend(image, ImageChops.screen(image, bloom), max(0.0, min(0.55, bloom_amount)))

        leak = Image.new("RGBA", image.size, (0, 0, 0, 0))
        leak_layer = Image.new("RGBA", image.size, (238, 165, 198, 0))
        leak_mask = Image.new("L", image.size, 0)
        leak_mask_draw = Image.effect_noise(image.size, 38).convert("L").filter(ImageFilter.GaussianBlur(radius=max(12, image.width // 30)))
        leak_mask = ImageChops.lighter(leak_mask, leak_mask_draw.point(lambda value: max(0, value - 88)))
        leak_layer.putalpha(leak_mask.point(lambda value: int(value * 0.34)))
        leak.alpha_composite(leak_layer)
        image = Image.alpha_composite(image.convert("RGBA"), leak).convert("RGB")

        grain_amount = float(settings.get("grain", 0.08))
        noise = Image.effect_noise(image.size, 28).convert("L")
        noise_rgb = Image.merge("RGB", (noise, noise, noise))
        image = Image.blend(image, ImageChops.overlay(image, noise_rgb), max(0.0, min(0.35, grain_amount)))

        vignette_amount = float(settings.get("vignette", 0.16))
        vignette = Image.new("L", image.size, 0)
        center = Image.new("L", image.size, 255)
        center = center.resize((max(1, image.width // 2), max(1, image.height // 2)), Image.Resampling.BILINEAR)
        vignette.paste(center, (image.width // 4, image.height // 4))
        vignette = vignette.filter(ImageFilter.GaussianBlur(radius=max(18, image.width // 7)))
        darkened = ImageEnhance.Brightness(image).enhance(1.0 - max(0.0, min(0.55, vignette_amount)))
        image = Image.composite(image, darkened, vignette)
        return image

    @staticmethod
    def _with_opacity(image: Image.Image, opacity: float) -> Image.Image:
        opacity = max(0.0, min(1.0, opacity))
        alpha = image.getchannel("A").point(lambda value: int(value * opacity))
        image = image.copy()
        image.putalpha(alpha)
        return image

    @staticmethod
    def _clamp(value: float) -> int:
        return max(0, min(255, int(value)))

