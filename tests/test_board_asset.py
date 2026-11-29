# test_board_asset.py
"""
Unit tests for code-generated procedural chessboard asset system.

Verifies:
1. Procedural generation of chessboard surface via code without external image files.
2. Arbitrary scaling to any resolution (custom width/height and square_size).
3. Mathematical precision and strict alternation of 64 chessboard squares.
4. Correct chess square polarity (a1 dark, h1 light, a8 light).
5. Seamless integration with Assets.load_assets() and Assets.switch_asset_pack().
6. Integration with ChessRenderer.draw_board() at dynamic resolutions.
7. Procedural metadata tracking and theme color presets.
"""

import unittest
import pygame
import chess
import sys
from pathlib import Path

# Add src2 to sys.path
SRC2_DIR = Path(__file__).resolve().parent.parent / "src2"
if str(SRC2_DIR) not in sys.path:
    sys.path.insert(0, str(SRC2_DIR))

import Assets
from renderer import ChessRenderer
from coordinates import board_coords_to_square


class TestProceduralBoardAsset(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.init()
        cls.screen = pygame.display.set_mode((1200, 900))

    def test_default_procedural_board_generation(self):
        """Verify create_board_asset generates standard 800x800 surface with default colors."""
        board = Assets.create_board_asset()
        self.assertIsInstance(board, pygame.Surface)
        self.assertEqual(board.get_size(), (Assets.BOARD_WIDTH, Assets.BOARD_HEIGHT))
        self.assertTrue(Assets.is_procedural_board(board))

    def test_arbitrary_scaling_sizes(self):
        """Verify the board can scale cleanly to any size."""
        test_sizes = [
            (320, 320),
            (480, 480),
            (600, 600),
            (800, 800),
            (1024, 1024),
            (1200, 1200),
            (1600, 1600),
            (728, 728),   # Non-multiple of 8
            (555, 555),   # Odd dimensions
        ]
        for w, h in test_sizes:
            board = Assets.create_board_asset(width=w, height=h)
            self.assertEqual(board.get_size(), (w, h), f"Failed for dimension ({w}, {h})")
            self.assertTrue(Assets.is_procedural_board(board))

    def test_square_size_parameter(self):
        """Verify square_size generates a board with width=8*square_size, height=8*square_size."""
        for sq_size in [30, 45, 60, 75, 100, 125, 150]:
            board = Assets.create_board_asset(square_size=sq_size)
            expected = sq_size * 8
            self.assertEqual(board.get_size(), (expected, expected))

    def test_checkerboard_colors_and_polarity(self):
        """Verify all 64 squares strictly follow alternating colors and chess polarity."""
        light_color = (245, 245, 245)
        dark_color = (120, 120, 120)
        size = 800
        board = Assets.create_board_asset(width=size, height=size, light_color=light_color, dark_color=dark_color)

        sq_w = size // 8
        sq_h = size // 8

        for row in range(8):
            for col in range(8):
                # Sample center of each square
                cx = col * sq_w + sq_w // 2
                cy = row * sq_h + sq_h // 2
                pixel = board.get_at((cx, cy))[:3]

                expected_color = light_color if (row + col) % 2 == 0 else dark_color
                self.assertEqual(
                    pixel,
                    expected_color,
                    f"Square at row={row}, col={col} color {pixel} did not match expected {expected_color}"
                )

        # In standard chess (White bottom, row 7 = rank 1, row 0 = rank 8):
        # a1 (col 0, row 7) must be dark
        a1_sq = board_coords_to_square(row=7, col=0, flipped=False)
        self.assertEqual(a1_sq, chess.A1)
        a1_pixel = board.get_at((sq_w // 2, 7 * sq_h + sq_h // 2))[:3]
        self.assertEqual(a1_pixel, dark_color, "a1 square must be a dark square")

        # h1 (col 7, row 7) must be light ("white on right")
        h1_sq = board_coords_to_square(row=7, col=7, flipped=False)
        self.assertEqual(h1_sq, chess.H1)
        h1_pixel = board.get_at((7 * sq_w + sq_w // 2, 7 * sq_h + sq_h // 2))[:3]
        self.assertEqual(h1_pixel, light_color, "h1 square must be a light square")

        # a8 (col 0, row 0) must be light
        a8_sq = board_coords_to_square(row=0, col=0, flipped=False)
        self.assertEqual(a8_sq, chess.A8)
        a8_pixel = board.get_at((sq_w // 2, sq_h // 2))[:3]
        self.assertEqual(a8_pixel, light_color, "a8 square must be a light square")

    def test_theme_color_presets(self):
        """Verify custom theme presets produce distinct square colors."""
        for theme_name, palette in Assets.BOARD_THEMES.items():
            board = Assets.create_board_asset(
                width=400,
                height=400,
                light_color=palette["light"],
                dark_color=palette["dark"]
            )
            colors = Assets.get_board_colors(board)
            self.assertEqual(colors[0], palette["light"])
            self.assertEqual(colors[1], palette["dark"])

    def test_load_assets_uses_procedural_board(self):
        """Verify Assets.load_assets generates the board via code without requiring DefaultBoard.png."""
        board, pieces = Assets.load_assets("Default")
        self.assertIsNotNone(board)
        self.assertEqual(board.get_size(), (Assets.BOARD_WIDTH, Assets.BOARD_HEIGHT))
        self.assertTrue(Assets.is_procedural_board(board))

    def test_renderer_draw_board_procedural_scaling(self):
        """Verify ChessRenderer.draw_board dynamically regenerates sharp procedural boards for various square sizes."""
        renderer = ChessRenderer(screen=self.screen, board_x=50, board_y=50, square_size=100)
        board = Assets.create_board_asset(800, 800)

        # Initial render at 100px square_size (800x800)
        renderer.draw_board(board, flipped=False)
        self.assertEqual(renderer._cached_board_size, (800, 800))

        # Dynamically change layout to 75px square_size (600x600)
        renderer.update_layout(width=1000, height=700)
        expected_size = 8 * renderer.square_size
        renderer.draw_board(board, flipped=False)
        self.assertEqual(renderer._cached_board_size, (expected_size, expected_size))
        self.assertEqual(renderer._cached_board_scaled.get_size(), (expected_size, expected_size))

        # Test with board_image=None (procedural fallback directly in renderer)
        renderer.draw_board(None, flipped=True)
        self.assertIsNotNone(renderer._cached_board_scaled)


if __name__ == "__main__":
    unittest.main()
