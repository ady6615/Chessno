# Assets.py
"""
Asset management system for Chessno.

Handles:
- Board and piece sprite loading with case-insensitive filesystem fallback
- High quality aspect-ratio preserving piece scaling
- Dynamic asset pack switching (themes)
- Audio system with custom WAV file support and synthetic procedural fallback
- Configurable geometry and piece sizes
"""

import math
import array
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
import pygame
import chess

# ============================================================
# 1. CONFIGURATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent

# All asset packs are stored inside this directory.
ASSET_PACKS_DIR = BASE_DIR / "assets"

# Default theme loaded when the game starts.
DEFAULT_ASSET_PACK = "Default"

# Current active theme.
ACTIVE_ASSET_PACK = DEFAULT_ASSET_PACK

# Board dimensions used for rendering.
BOARD_WIDTH = 800
BOARD_HEIGHT = 800

# Board colors for procedural board asset generation
BOARD_LIGHT_COLOR: Tuple[int, int, int] = (243, 243, 244)
BOARD_DARK_COLOR: Tuple[int, int, int] = (129, 130, 133)

# Aesthetic theme color presets for procedural boards
BOARD_THEMES: Dict[str, Dict[str, Tuple[int, int, int]]] = {
    "default": {"light": (243, 243, 244), "dark": (129, 130, 133)},
    "slate": {"light": (243, 243, 244), "dark": (129, 130, 133)},
    "wood": {"light": (240, 217, 181), "dark": (181, 136, 99)},
    "emerald": {"light": (235, 236, 208), "dark": (115, 149, 82)},
    "ocean": {"light": (232, 235, 239), "dark": (125, 148, 173)},
    "midnight": {"light": (220, 222, 228), "dark": (70, 76, 92)},
}

_PROCEDURAL_BOARDS: set = set()
_PROCEDURAL_BOARD_INFO: Dict[int, Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = {}


def create_board_asset(
    width: int = BOARD_WIDTH,
    height: int = BOARD_HEIGHT,
    light_color: Tuple[int, int, int] = BOARD_LIGHT_COLOR,
    dark_color: Tuple[int, int, int] = BOARD_DARK_COLOR,
    square_size: Optional[int] = None,
) -> pygame.Surface:
    """
    Generate an 8x8 chessboard asset purely in code without relying on an image file.
    Scales mathematically to any given width, height, or square_size with zero distortion or blur.

    Args:
        width: Total board pixel width (defaults to BOARD_WIDTH = 800).
        height: Total board pixel height (defaults to BOARD_HEIGHT = 800).
        light_color: RGB tuple for light squares (defaults to (243, 243, 244)).
        dark_color: RGB tuple for dark squares (defaults to (129, 130, 133)).
        square_size: If provided, overrides width and height to square_size * 8.

    Returns:
        pygame.Surface: Crisp 8x8 chessboard surface.
    """
    if square_size is not None and square_size > 0:
        width = int(square_size * 8)
        height = int(square_size * 8)

    width = max(8, int(width))
    height = max(8, int(height))

    surface = pygame.Surface((width, height))

    # Render all 64 squares with exact proportional integer pixel mapping
    for row in range(8):
        y0 = int(round(row * height / 8.0))
        y1 = int(round((row + 1) * height / 8.0))
        sq_h = max(1, y1 - y0)
        for col in range(8):
            x0 = int(round(col * width / 8.0))
            x1 = int(round((col + 1) * width / 8.0))
            sq_w = max(1, x1 - x0)
            col_color = light_color if (row + col) % 2 == 0 else dark_color
            pygame.draw.rect(surface, col_color, (x0, y0, sq_w, sq_h))

    # Register as procedural so renderers can regenerate it at native resolution if geometry changes
    _PROCEDURAL_BOARDS.add(id(surface))
    _PROCEDURAL_BOARD_INFO[id(surface)] = (light_color, dark_color)

    if pygame.display.get_surface() is not None:
        try:
            converted = surface.convert()
            _PROCEDURAL_BOARDS.add(id(converted))
            _PROCEDURAL_BOARD_INFO[id(converted)] = (light_color, dark_color)
            return converted
        except Exception:
            pass

    return surface


# Convenience alias
generate_board_surface = create_board_asset


def is_procedural_board(surface: Optional[pygame.Surface]) -> bool:
    """Return True if the board surface was generated programmatically in code."""
    if surface is None:
        return True
    return id(surface) in _PROCEDURAL_BOARDS


def get_board_colors(surface: Optional[pygame.Surface]) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
    """Return (light_color, dark_color) for a procedural board surface."""
    if surface is not None and id(surface) in _PROCEDURAL_BOARD_INFO:
        return _PROCEDURAL_BOARD_INFO[id(surface)]
    return (BOARD_LIGHT_COLOR, BOARD_DARK_COLOR)

# ------------------------------------------------------------
# Individual piece sizes.
# Format: piece_code: (maximum_width, maximum_height)
#
# These are maximum bounds, not forced image dimensions.
# Original aspect ratios are preserved.
# ------------------------------------------------------------
PIECE_SIZES = {
    "wr": (80, 80),
    "wk": (80, 80),
    "wb": (80, 80),
    "wa": (90, 90),
    "wq": (90, 90),
    "wp": (65, 65),

    "br": (80, 80),
    "bk": (80, 80),
    "bb": (80, 80),
    "ba": (90, 90),
    "bq": (90, 90),
    "bp": (65, 65),
}

# Piece codes mapping to image filenames inside the pack's "pieces" directory.
PIECE_FILES = {
    "wr": "W_Rook.png",
    "wk": "W_Knight.png",
    "wb": "W_Bishop.png",
    "wa": "W_King.png",
    "wq": "W_Queen.png",
    "wp": "W_Pawn.png",

    "br": "B_Rook.png",
    "bk": "B_Knight.png",
    "bb": "B_Bishop.png",
    "ba": "B_King.png",
    "bq": "B_Queen.png",
    "bp": "B_Pawn.png",
}

# Optional sounds. Consistent filenames across asset packs.
SOUND_FILES = {
    "move": "Move.wav",
    "capture": "Capture.wav",
    "invalid": "Invalid.wav",
    "check": "Check.wav",
    "castle": "Castle.wav",
    "promotion": "Promotion.wav",
    "game_start": "GameStart.wav",
    "game_over": "GameOver.wav",
    "card_shuffle": "CardShuffle.wav",
    "card_flip": "CardFlip.wav",
    "dash": "Dash.wav",
}


# ============================================================
# 2. ASSET STATE
# ============================================================

BOARD_IMAGE: Optional[pygame.Surface] = None
PIECE_IMAGES: Dict[str, pygame.Surface] = {}
SOUNDS: Dict[str, Optional[pygame.mixer.Sound]] = {name: None for name in SOUND_FILES}
SOUND_ENABLED: bool = True
SOUND_VOLUME: float = 0.8
SOUND_PACKS_DIR: Path = ASSET_PACKS_DIR / "sound_packs"
ACTIVE_SOUND_PACK: str = "Default"


# ============================================================
# 3. HELPER FUNCTIONS
# ============================================================

def resolve_file_case_insensitive(directory: Path, target_filename: str) -> Optional[Path]:
    """
    Locate a file in `directory`, matching case-insensitively if an exact match is missing.
    Protects against discrepancies like 'W_BIshop.png' vs 'W_Bishop.png'.
    """
    if not directory.is_dir():
        return None

    # Check direct path first (fast path)
    direct_path = directory / target_filename
    if direct_path.is_file():
        return direct_path

    # Search directory case-insensitively
    target_lower = target_filename.lower()
    for child in directory.iterdir():
        if child.is_file() and child.name.lower() == target_lower:
            return child

    return None


def load_image(path: Path) -> pygame.Surface:
    """Load an image with transparency support and clean error reporting."""
    if not path.is_file():
        raise FileNotFoundError(
            f"\nAsset image not found: {path}\n"
            "Please check that the file exists and is located in the correct asset folder."
        )

    try:
        image = pygame.image.load(str(path))
    except pygame.error as err:
        raise RuntimeError(f"Failed to load image at '{path}': {err}")

    # convert_alpha() requires an active display mode
    if pygame.display.get_surface() is not None:
        image = image.convert_alpha()

    return image


def resize_to_fit(image: pygame.Surface, max_size: Tuple[int, int]) -> pygame.Surface:
    """
    Fit an image inside maximum dimensions without stretching
    or enlarging it beyond its original pixel dimensions.
    """
    max_width, max_height = max_size
    original_width, original_height = image.get_size()

    scale = min(
        max_width / original_width,
        max_height / original_height,
        1.0,
    )

    new_width = max(1, round(original_width * scale))
    new_height = max(1, round(original_height * scale))

    if (new_width, new_height) == image.get_size():
        return image

    return pygame.transform.smoothscale(image, (new_width, new_height))


# ============================================================
# 4. SOUND LOADING & SYNTHESIS
# ============================================================

def _generate_procedural_sound(sound_type: str) -> Optional[pygame.mixer.Sound]:
    """
    Generate pleasant, lightweight procedural audio tones when sound files are absent.
    Ensures tactile audio feedback out-of-the-box.
    """
    try:
        if pygame.mixer.get_init() is None:
            return None

        sample_rate = 22050
        
        # Audio recipes: list of (freq_hz, duration_sec, amplitude)
        recipes = {
            "move": [(420, 0.05, 12000), (320, 0.04, 8000)],
            "capture": [(620, 0.05, 15000), (840, 0.07, 13000)],
            "castle": [(380, 0.04, 11000), (500, 0.06, 12000)],
            "check": [(780, 0.08, 16000), (980, 0.12, 18000)],
            "promotion": [(523, 0.06, 13000), (659, 0.06, 14000), (784, 0.12, 16000)],
            "invalid": [(180, 0.09, 14000), (140, 0.12, 12000)],
            "game_start": [(440, 0.08, 12000), (554, 0.08, 14000), (659, 0.14, 15000)],
            "game_over": [(659, 0.10, 14000), (554, 0.10, 12000), (440, 0.20, 15000)],
            "card_shuffle": [
                (280, 0.04, 7000),
                (360, 0.04, 8000),
                (440, 0.04, 9000),
                (520, 0.04, 9000),
                (400, 0.04, 8000),
                (480, 0.05, 9000),
            ],
            "card_flip": [
                (520, 0.03, 11000),
                (740, 0.06, 15000),
            ],
            "dash": [
                (280, 0.03, 11000),
                (440, 0.03, 13000),
                (660, 0.04, 15000),
                (880, 0.05, 14000),
                (520, 0.04, 9000),
            ],
        }

        recipe = recipes.get(sound_type)
        if not recipe:
            return None

        total_samples = sum(int(sample_rate * dur) for _, dur, _ in recipe)
        raw_buffer = array.array("h")

        for freq, dur, amp in recipe:
            num_samples = int(sample_rate * dur)
            for i in range(num_samples):
                # Apply envelope decay
                decay = 1.0 - (i / num_samples)
                sample = int(amp * decay * math.sin(2.0 * math.pi * freq * (i / sample_rate)))
                raw_buffer.append(max(-32768, min(32767, sample)))

        return pygame.mixer.Sound(buffer=raw_buffer)
    except Exception:
        return None


def load_sounds(pack_dir: Path) -> Dict[str, Optional[pygame.mixer.Sound]]:
    """
    Load available sounds from the selected pack.
    Falls back to procedural tones if audio files are not present in the pack.
    """
    sounds: Dict[str, Optional[pygame.mixer.Sound]] = {name: None for name in SOUND_FILES}

    # Initialize audio mixer if not already active
    try:
        if pygame.mixer.get_init() is None:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    except pygame.error as err:
        print(f"Warning: Audio device unavailable: {err}")
        return sounds

    sounds_dir = pack_dir / "sounds"
    active_sound_pack_dir = SOUND_PACKS_DIR / ACTIVE_SOUND_PACK if ACTIVE_SOUND_PACK != "Default" else None

    for name, filename in SOUND_FILES.items():
        sound_loaded = False
        stem = Path(filename).stem

        # 1. Search candidate directories (sound pack first, then visual theme sounds)
        candidate_dirs = []
        if active_sound_pack_dir and active_sound_pack_dir.is_dir():
            candidate_dirs.append(active_sound_pack_dir)
        if sounds_dir.is_dir():
            candidate_dirs.append(sounds_dir)

        for sdir in candidate_dirs:
            file_path = resolve_file_case_insensitive(sdir, filename)
            if not file_path:
                for ext in (".wav", ".mp3", ".ogg", ".flac", ".aac"):
                    cand = resolve_file_case_insensitive(sdir, f"{stem}{ext}")
                    if cand:
                        file_path = cand
                        break
            if file_path:
                try:
                    sound = pygame.mixer.Sound(str(file_path))
                    sound.set_volume(SOUND_VOLUME)
                    sounds[name] = sound
                    sound_loaded = True
                    break
                except pygame.error as err:
                    print(f"Warning: Could not load sound '{file_path}': {err}")

        # Fallback to procedural synthesis if file wasn't found
        if not sound_loaded:
            synthetic_sound = _generate_procedural_sound(name)
            if synthetic_sound:
                synthetic_sound.set_volume(SOUND_VOLUME * 0.6)
                sounds[name] = synthetic_sound

    return sounds


def create_hero_piece_asset(
    queen_surf: pygame.Surface,
    knight_surf: pygame.Surface,
    is_white: bool = True,
) -> pygame.Surface:
    """
    Synthesize the combined Queen + Knight 'Hero' piece asset.
    Features:
    - Glowing hero radiant aura and emblem border
    - Harmoniously composited Queen crown (left) and Knight head (right)
    - Distinctive White (golden champion) and Black (dark mystic) theme styling
    """
    size = 90
    canvas = pygame.Surface((size, size), pygame.SRCALPHA)
    cx, cy = size // 2, size // 2

    # 1. Radiant Aura & Emblem Badge
    aura_color = (255, 215, 60, 45) if is_white else (185, 80, 255, 45)
    border_color = (255, 220, 100, 140) if is_white else (200, 110, 255, 140)
    pygame.draw.circle(canvas, aura_color, (cx, cy), 38)
    pygame.draw.circle(canvas, border_color, (cx, cy), 38, width=2)

    # 2. Rescale Queen & Knight components to fit harmoniously side-by-side
    q_scale = 0.82
    k_scale = 0.76

    qw = max(10, int(queen_surf.get_width() * q_scale))
    qh = max(10, int(queen_surf.get_height() * q_scale))
    q_scaled = pygame.transform.smoothscale(queen_surf, (qw, qh))

    kw = max(10, int(knight_surf.get_width() * k_scale))
    kh = max(10, int(knight_surf.get_height() * k_scale))
    k_scaled = pygame.transform.smoothscale(knight_surf, (kw, kh))

    # Base alignment at bottom
    base_y = size - 8
    q_x = 6
    q_y = base_y - qh

    k_x = size - kw - 6
    k_y = base_y - kh

    # 3. Blit Queen on left, Knight on right
    canvas.blit(q_scaled, (q_x, q_y))
    canvas.blit(k_scaled, (k_x, k_y))

    # 4. Hero Crest Star at top center
    star_col = (255, 235, 130) if is_white else (230, 160, 255)
    pygame.draw.polygon(
        canvas,
        star_col,
        [
            (cx, cy - 35), (cx + 3, cy - 31), (cx + 8, cy - 31),
            (cx + 4, cy - 27), (cx + 6, cy - 22), (cx, cy - 25),
            (cx - 6, cy - 22), (cx - 4, cy - 27), (cx - 8, cy - 31),
            (cx - 3, cy - 31)
        ],
    )

    return canvas


def get_hero_piece_asset(color: chess.Color, piece_images: Dict[str, pygame.Surface]) -> pygame.Surface:
    """Return synthesized Hero asset ('wh' or 'bh'), generating and caching it if not yet present."""
    key = "wh" if color == chess.WHITE else "bh"
    if key in piece_images:
        return piece_images[key]
    q_key = "wq" if color == chess.WHITE else "bq"
    k_key = "wk" if color == chess.WHITE else "bk"
    q_img = piece_images.get(q_key)
    k_img = piece_images.get(k_key)
    if q_img and k_img:
        hero_img = create_hero_piece_asset(q_img, k_img, is_white=(color == chess.WHITE))
        piece_images[key] = hero_img
        return hero_img
    return piece_images.get(q_key) or pygame.Surface((90, 90), pygame.SRCALPHA)


# ============================================================
# 5. ASSET PACK LOADING
# ============================================================

def load_assets(pack_name: Optional[str] = None) -> Tuple[pygame.Surface, Dict[str, pygame.Surface]]:
    """
    Load a complete asset pack by folder name.

    Returns:
        (board_surface, dictionary_of_piece_surfaces)
    """
    global ACTIVE_ASSET_PACK, BOARD_IMAGE, PIECE_IMAGES, SOUNDS

    if pack_name is None:
        pack_name = ACTIVE_ASSET_PACK

    pack_dir = ASSET_PACKS_DIR / pack_name

    if not pack_dir.is_dir():
        available = get_available_packs()
        raise FileNotFoundError(
            f"\nAsset pack folder not found: '{pack_name}'\n"
            f"Expected location: {pack_dir}\n"
            f"Available packs: {available}\n"
        )

    # 1. Obtain board asset (procedurally generated in code, or custom user image if specified in pack)
    boards_dir = pack_dir / "Boards"
    custom_board_path = None
    if pack_name != "Default" and boards_dir.is_dir():
        # Check if pack contains a custom board image that is NOT the default template
        custom_images = [
            f for f in boards_dir.iterdir()
            if f.is_file()
            and f.suffix.lower() in [".png", ".jpg", ".jpeg", ".webp"]
            and f.name.lower() != "defaultboard.png"
        ]
        if custom_images:
            custom_board_path = custom_images[0]

    if custom_board_path:
        raw_board = load_image(custom_board_path)
        board = pygame.transform.smoothscale(raw_board, (BOARD_WIDTH, BOARD_HEIGHT))
    else:
        # Generate the board asset purely using code - scales cleanly to any size without image dependencies
        board = create_board_asset(BOARD_WIDTH, BOARD_HEIGHT)

    # 2. Locate and load piece images
    pieces_dir = pack_dir / "pieces"
    if not pieces_dir.is_dir():
        raise FileNotFoundError(
            f"Asset pack '{pack_name}' is missing the required 'pieces' directory: {pieces_dir}"
        )

    pieces: Dict[str, pygame.Surface] = {}
    missing_pieces = []

    for code, expected_filename in PIECE_FILES.items():
        piece_path = resolve_file_case_insensitive(pieces_dir, expected_filename)
        if not piece_path:
            # Check for alternate filenames in pieces directory using smart matcher
            try:
                from asset_pack_creator import match_piece_file
                all_children = [c for c in pieces_dir.iterdir() if c.is_file() and c.suffix.lower() in [".png", ".jpg", ".jpeg", ".webp", ".bmp"]]
                for child in all_children:
                    if match_piece_file(child, siblings=all_children) == code:
                        piece_path = child
                        break
            except Exception:
                pass

        if not piece_path:
            # Fallback to Default pack piece instead of failing
            default_pack_dir = ASSET_PACKS_DIR / "Default" / "pieces"
            piece_path = resolve_file_case_insensitive(default_pack_dir, expected_filename)
            if piece_path:
                print(f"Notice: Piece '{code}' ({expected_filename}) missing in '{pack_name}', using default asset fallback.")

        if not piece_path:
            missing_pieces.append(f"{code} ({expected_filename})")
            continue

        raw_img = load_image(piece_path)
        scaled_img = resize_to_fit(raw_img, PIECE_SIZES[code])
        pieces[code] = scaled_img

    if missing_pieces:
        raise FileNotFoundError(
            f"Asset pack '{pack_name}' is missing required piece images:\n"
            + "\n".join(f"  - {p}" for p in missing_pieces)
        )

    # 3. Load sounds
    sounds = load_sounds(pack_dir)

    # Commit active state
    ACTIVE_ASSET_PACK = pack_name
    BOARD_IMAGE = board
    PIECE_IMAGES = pieces
    SOUNDS = sounds

    print(f"Asset pack loaded: '{ACTIVE_ASSET_PACK}' ({len(pieces)} pieces)")
    return BOARD_IMAGE, PIECE_IMAGES


def switch_asset_pack(pack_name: str) -> Tuple[pygame.Surface, Dict[str, pygame.Surface]]:
    """Switch active theme and return updated board and piece surfaces."""
    return load_assets(pack_name)


def get_active_asset_pack() -> str:
    """Return the name of the currently active theme."""
    return ACTIVE_ASSET_PACK


def get_available_packs() -> List[str]:
    """Return names of valid asset packs present in the assets folder."""
    if not ASSET_PACKS_DIR.is_dir():
        return []

    packs = []
    for folder in ASSET_PACKS_DIR.iterdir():
        if not folder.is_dir():
            continue
        # A valid pack must contain pieces directory (or pieces images)
        if (folder / "pieces").is_dir():
            packs.append(folder.name)
        elif (folder / "Boards").is_dir() and any(folder.glob("*.png")):
            packs.append(folder.name)

    return sorted(packs)


# ============================================================
# 6. SOUND CONTROLS
# ============================================================

def is_sound_enabled() -> bool:
    return SOUND_ENABLED


def set_sound_enabled(enabled: bool) -> None:
    global SOUND_ENABLED
    SOUND_ENABLED = enabled


def toggle_sound() -> bool:
    global SOUND_ENABLED
    SOUND_ENABLED = not SOUND_ENABLED
    return SOUND_ENABLED


def get_sound(name: str) -> Optional[pygame.mixer.Sound]:
    if name not in SOUND_FILES:
        raise KeyError(f"Unknown sound '{name}'. Available: {list(SOUND_FILES)}")
    return SOUNDS.get(name)


def play_sound(name: str) -> bool:
    """Play sound by identifier (e.g. 'move', 'capture', 'check', 'castle', 'invalid')."""
    if not SOUND_ENABLED:
        return False

    sound = get_sound(name)
    if sound is None:
        return False

    try:
        sound.play()
        return True
    except pygame.error:
        return False


def set_sound_volume(name: str, volume: float) -> bool:
    """Set sound volume between 0.0 and 1.0."""
    if not 0.0 <= volume <= 1.0:
        raise ValueError("Volume must be between 0.0 and 1.0.")

    sound = get_sound(name)
    if sound is None:
        return False

    sound.set_volume(volume)
    return True


# ============================================================
# 7. SOUND PACK MANAGEMENT
# ============================================================

def get_available_sound_packs() -> List[str]:
    """Return names of all available sound asset packs."""
    packs = ["Default"]
    if SOUND_PACKS_DIR.is_dir():
        for folder in SOUND_PACKS_DIR.iterdir():
            if folder.is_dir() and folder.name != "Default":
                # Must contain at least one audio file
                audio_files = [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in [".wav", ".mp3", ".ogg", ".flac"]]
                if audio_files:
                    packs.append(folder.name)
    return sorted(list(set(packs)))


def get_active_sound_pack() -> str:
    """Return the name of the currently active sound pack."""
    return ACTIVE_SOUND_PACK


def load_sound_pack(pack_name: str) -> Dict[str, Optional[pygame.mixer.Sound]]:
    """
    Load a sound pack into the global SOUNDS dictionary and activate it.
    Supports packs stored in `src2/assets/sound_packs/<pack_name>` as well as
    fallback procedural sounds.
    """
    global ACTIVE_SOUND_PACK, SOUNDS

    if pygame.mixer.get_init() is None:
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
        except pygame.error as err:
            print(f"Warning: Audio device unavailable: {err}")
            return SOUNDS

    new_sounds: Dict[str, Optional[pygame.mixer.Sound]] = {name: None for name in SOUND_FILES}
    pack_dir = SOUND_PACKS_DIR / pack_name if pack_name != "Default" else None

    for name, filename in SOUND_FILES.items():
        loaded = False
        stem = Path(filename).stem
        if pack_dir and pack_dir.is_dir():
            file_path = resolve_file_case_insensitive(pack_dir, filename)
            if not file_path:
                for ext in (".wav", ".mp3", ".ogg", ".flac", ".aac"):
                    cand = resolve_file_case_insensitive(pack_dir, f"{stem}{ext}")
                    if cand:
                        file_path = cand
                        break
            if file_path:
                try:
                    sound = pygame.mixer.Sound(str(file_path))
                    sound.set_volume(SOUND_VOLUME)
                    new_sounds[name] = sound
                    loaded = True
                except pygame.error as err:
                    print(f"Warning: Could not load sound '{file_path}': {err}")

        # Fallback to procedural sound
        if not loaded:
            synthetic_sound = _generate_procedural_sound(name)
            if synthetic_sound:
                synthetic_sound.set_volume(SOUND_VOLUME * 0.6)
                new_sounds[name] = synthetic_sound

    ACTIVE_SOUND_PACK = pack_name
    SOUNDS = new_sounds
    print(f"Sound pack loaded: '{ACTIVE_SOUND_PACK}' ({len(SOUNDS)} sounds active)")
    return SOUNDS


def switch_sound_pack(pack_name: str) -> Dict[str, Optional[pygame.mixer.Sound]]:
    """Switch active sound pack immediately."""
    return load_sound_pack(pack_name)
