from pathlib import Path

import arcade

# Constants
WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
WINDOW_TITLE = "Platformer"
PLAYER_FRAME_SIZE = (128, 128)
GROUND_HEIGHT = 96
WALK_SPEED = 180
RUN_SPEED = 360
GRAVITY = 1400
JUMP_SPEED = 450


class GameView(arcade.Window):
    """
    Main application class.
    """

    def __init__(self):

        # Call the parent class and set up the window
        super().__init__(WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE)

        arcade.resources.add_resource_handle(
            "player",
            (Path(__file__).parent / "assets" / "sprites" / "player").resolve(),
        )
        self.animation_frames = {
            "idle": arcade.load_spritesheet(":player:Idle.png").get_texture_grid(
                size=PLAYER_FRAME_SIZE, columns=6, count=6
            ),
            "walk": arcade.load_spritesheet(":player:Walk.png").get_texture_grid(
                size=PLAYER_FRAME_SIZE, columns=8, count=8
            ),
            "run": arcade.load_spritesheet(":player:Run.png").get_texture_grid(
                size=PLAYER_FRAME_SIZE, columns=8, count=8
            ),
            "attack_1": arcade.load_spritesheet(
                ":player:Attack_1.png"
            ).get_texture_grid(size=PLAYER_FRAME_SIZE, columns=6, count=6),
            "attack_2": arcade.load_spritesheet(
                ":player:Attack_2.png"
            ).get_texture_grid(size=PLAYER_FRAME_SIZE, columns=4, count=4),
            "shield": arcade.load_spritesheet(
                ":player:Shield.png"
            ).get_texture_grid(size=PLAYER_FRAME_SIZE, columns=2, count=2),
            "jump": arcade.load_spritesheet(":player:Jump.png").get_texture_grid(
                size=PLAYER_FRAME_SIZE, columns=12, count=12
            ),
        }

        self.player_sprite = arcade.Sprite(self.animation_frames["idle"][0])
        self.animation_texture_indices = {}
        next_texture_index = 1
        for animation, frames in self.animation_frames.items():
            self.animation_texture_indices[animation] = {}
            for facing_right in (True, False):
                indices = []
                for frame in frames:
                    texture = frame if facing_right else frame.flip_left_right()
                    self.player_sprite.append_texture(texture)
                    indices.append(next_texture_index)
                    next_texture_index += 1
                self.animation_texture_indices[animation][facing_right] = indices

        self.player_sprite.center_x = WINDOW_WIDTH // 2
        self.player_sprite.center_y = GROUND_HEIGHT + self.player_sprite.height / 2
        self.pressed_keys = set()
        self.facing_right = True
        self.current_animation = None
        self.animation_time = 0
        self.is_attacking = False
        self.current_attack = None
        self.attack_time = 0
        self.vertical_velocity = 0
        self.is_on_ground = True

        self.background_color = arcade.csscolor.CORNFLOWER_BLUE

    def setup(self):
        """Set up the game here. Call this function to restart the game."""
        self.pressed_keys.clear()
        self.player_sprite.center_y = GROUND_HEIGHT + self.player_sprite.height / 2
        self.vertical_velocity = 0
        self.is_on_ground = True
        self.is_attacking = False
        self.current_attack = None
        self.attack_time = 0

    def on_key_press(self, key, modifiers):
        attack_by_key = {
            arcade.key.E: "attack_1",
            arcade.key.R: "attack_2",
        }
        if (
            key in attack_by_key
            and key not in self.pressed_keys
            and not self.is_attacking
            and arcade.key.F not in self.pressed_keys
        ):
            self.is_attacking = True
            self.current_attack = attack_by_key[key]
            self.attack_time = 0
        if (
            key == arcade.key.SPACE
            and self.is_on_ground
            and not self.is_attacking
            and arcade.key.F not in self.pressed_keys
        ):
            self.vertical_velocity = JUMP_SPEED
            self.is_on_ground = False
        self.pressed_keys.add(key)

    def on_key_release(self, key, modifiers):
        self.pressed_keys.discard(key)

    def on_update(self, delta_time):
        dx = 0
        is_shielding = arcade.key.F in self.pressed_keys and not self.is_attacking
        if not self.is_attacking and not is_shielding:
            dx = int(arcade.key.D in self.pressed_keys) - int(
                arcade.key.Q in self.pressed_keys
            )
        is_moving = dx != 0

        if dx:
            self.facing_right = dx > 0

        if is_moving:
            speed = (
                RUN_SPEED
                if arcade.key.LSHIFT in self.pressed_keys
                or arcade.key.RSHIFT in self.pressed_keys
                else WALK_SPEED
            )
            self.player_sprite.center_x += dx * speed * delta_time

        half_width = self.player_sprite.width / 2
        half_height = self.player_sprite.height / 2
        self.player_sprite.center_x = max(
            half_width, min(WINDOW_WIDTH - half_width, self.player_sprite.center_x)
        )

        self.vertical_velocity -= GRAVITY * delta_time
        self.player_sprite.center_y += self.vertical_velocity * delta_time
        ground_level = GROUND_HEIGHT + half_height
        if self.player_sprite.center_y <= ground_level:
            self.player_sprite.center_y = ground_level
            self.vertical_velocity = 0
            self.is_on_ground = True

        if self.is_attacking:
            self.attack_time += delta_time
            attack_duration = len(self.animation_frames[self.current_attack]) * 0.1
            if self.attack_time >= attack_duration:
                self.is_attacking = False
                self.current_attack = None
                self.attack_time = 0

        is_running = (
            arcade.key.LSHIFT in self.pressed_keys
            or arcade.key.RSHIFT in self.pressed_keys
        )
        if self.is_attacking:
            animation = self.current_attack
        elif arcade.key.F in self.pressed_keys:
            animation = "shield"
        elif not self.is_on_ground:
            animation = "jump"
        elif not is_moving:
            animation = "idle"
        elif is_running:
            animation = "run"
        else:
            animation = "walk"
        animation_key = (animation, self.facing_right)
        if animation_key != self.current_animation:
            self.current_animation = animation_key
            self.animation_time = 0

        self.animation_time += delta_time
        if animation in ("attack_1", "attack_2"):
            last_frame = len(self.animation_frames[animation]) - 1
            frame_index = min(int(self.attack_time / 0.1), last_frame)
        elif animation == "jump":
            last_frame = len(self.animation_frames["jump"]) - 1
            frame_index = min(int(self.animation_time / 0.08), last_frame)
        else:
            frame_duration = {
                "idle": 0.16,
                "walk": 0.12,
                "run": 0.08,
                "shield": 0.2,
            }[animation]
            frame_index = int(self.animation_time / frame_duration) % len(
                self.animation_frames[animation]
            )
        self.player_sprite.set_texture(
            self.animation_texture_indices[animation][self.facing_right][frame_index]
        )

    def on_draw(self):
        """Render the screen."""

        # Clear the screen to the background color
        self.clear()

        arcade.draw_lbwh_rectangle_filled(
            0, 0, WINDOW_WIDTH, GROUND_HEIGHT, (105, 74, 47)
        )
        arcade.draw_lbwh_rectangle_filled(
            0, GROUND_HEIGHT - 12, WINDOW_WIDTH, 12, (81, 145, 71)
        )

        # Draw our sprites
        arcade.draw_sprite(self.player_sprite)


def main():
    """Main function"""
    window = GameView()
    window.setup()
    arcade.run()


if __name__ == "__main__":
    main()