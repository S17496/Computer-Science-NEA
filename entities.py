import pygame
import random 
import config
import math


class Entity(pygame.sprite.Sprite):
    # Constructor
        def __init__(self, x: int, y: int, image: str) -> None:
            super().__init__()

            # Pygame convention for sprites. Attributes kept public.
            self.image = pygame.image.load(image)
            self.rect = self.image.get_rect(topleft=(x, y))

        def update(self) -> None:
            return


class StaticEntity(Entity):
    def __init__(self, x: int, y: int, image: str) -> None:
        super().__init__(x, y, image)

        self.__health = 0
        self.__drops = {}
        self.__dimensions = ()


    def take_damage(self, damage: int) -> None:

        self.__health -= damage 

        if self.__health < 0:
            self.__health = 0


    def get_dimensions(self) -> tuple:
        return self.__dimensions


    def update(self, screen, camera) -> None:
        screen.blit(self.image, (self.rect.x - camera.get_x(), self.rect.y - camera.get_y()))


    def __destroy(self) -> dict:
        return self.__drops


class Tree(StaticEntity):
    def __init__(self, x: int, y: int, image: str) -> None:
        super().__init__(x, y, image)

        self.__health = 100
        self.__drops = {"5": random.randint(5, 20)}
        self.__dimensions = (2,10)


    def get_dimensions(self) -> tuple:
        return self.__dimensions


class Sapling(StaticEntity):

    def __init__(self, x: int, y: int, image: str) -> None:
        super().__init__(x, y, image)

        self.__health = 1
        self.__drops = {}
        self.__age = 0


    def request_to_grow(self) -> bool:

        if self.__age < config.TREE_GROW_TIME:
            self.__age += 1

        if self.__age == config.TREE_GROW_TIME:
            return True

        return False


    


class ItemEntity(Entity):
    # Constructor
    def __init__(self, x: int, y: int, image: str, item) -> None:
        super().__init__(x, y, image)
        self.__time = 0
        self.__item = item
        self.__vel_y = 0
        self.__gravity = config.GRAVITY

    def get_item(self) -> object:
        return self.__item

    def update(self, tiles, item_entities):

        # Apply vertical movement
        self.rect.y += self.__vel_y
        self.__vel_y += self.__gravity 

        # Collisions
        for rect in tiles:
            if self.rect.colliderect(rect):
                if self.__vel_y > 0:
                    self.rect.bottom = rect.top
                    self.__vel_y = 0
                elif self.__vel_y < 0:
                    self.rect.top = rect.bottom
                    self.__vel_y = 0


        for item_entity in item_entities:

            if item_entity is self:
                continue

            merge_range = config.ITEM_ENTITY_MERGE_RANGE * config.TILE_SIZE
            if abs(self.rect.centerx - item_entity.rect.centerx) > merge_range or abs(self.rect.centery - item_entity.rect.centery) > merge_range:
                continue

            item = item_entity.get_item()
            total = self.__item.get_quantity() + item.get_quantity()

            if item.get_name() == self.__item.get_name() and total <= self.__item.get_max_stack():
                item.set_quantity(total)
                self.__item.set_quantity(0)

        # Despawn items
        if self.__item.get_quantity() == 0 or self.__time >= config.DESPAWN_ITEM_TIME:
            self.kill()

        self.__time += 1



class Enemy(Entity):

    def __init__(self, x: int, y: int, image: str, aggro_distance) -> None:
        super().__init__(x, y, image)
        self._aggro_distance = aggro_distance


    def _within_range(self, player_rect) -> bool:

        if (self.rect.x - player_rect.x) ** 2 + (self.rect.y - player_rect.y) ** 2 > self.__aggro_distance ** 2:
            return False 

        return True


    def update(self, player_rect, tiles) -> None:
        return self._movement_ai(player_rect, tiles)


    def _movement_ai(self, player_rect, tiles) -> None:
        """Enemy decides where to move.."""
        return


class Zombie(Enemy):
    def __init__(self, x: int, y: int, image: str = "assets/entities/zombie.png", aggro_distance = config.TILE_SIZE * 20) -> None:
        super().__init__(x, y, image, aggro_distance)
        self.__speed = 1
        self.__jump_strength = -14
        self.__on_ground = False
        self.__vel_y = 0
        self.__idle = True



    def update(self, player_rect: pygame.Rect, tiles: list) -> None:

        self._movement_ai(player_rect, tiles)
        self.__vertical_motion(tiles)


    def _movement_ai(self, player_rect: pygame.Rect, tiles: list) -> None:
        """Enemy decides where to move."""

        player_distance = player_rect.x - self.rect.x

        if player_distance > self._aggro_distance:
            return

        if player_distance > 0:
            return self.__move_right(tiles)

        if player_distance < 0:
            return self.__move_left(tiles)
            


    def __move_right(self, tiles) -> None:

        for _ in range(int(self.__speed)):

            self.rect.x += 1

            for rect in tiles:
                if self.rect.colliderect(rect):

                    self.rect.right = rect.left


    def __move_left(self, tiles) -> None:

        for _ in range(int(self.__speed)):

            self.rect.x -= 1

            for rect in tiles:
                if self.rect.colliderect(rect):

                    self.rect.left = rect.right


    def __jump(self) -> None:

        if self.__on_ground:
            self.__vel_y = self.__jump_strength
            self.__on_ground = False


    def __vertical_motion(self, tiles) -> None:
        """Zombie moves vertically and accelerates due to gravity."""

        for _ in range(abs(int(self.__vel_y))):

            if self.__vel_y > 0:
                self.rect.y += 1

            if self.__vel_y < 0:
                self.rect.y -= 1

            for rect in tiles:

                if self.rect.colliderect(rect):

                    if self.__vel_y > 0:
                        self.rect.bottom = rect.top
                        self.__on_ground = True
                        self.__vel_y = 0
                        return

                    elif self.__vel_y < 0:
                        self.rect.top = rect.bottom

        self.__vel_y += config.GRAVITY


class FlyingEnemy(Enemy):

    def __init__(self, x: int, y: int, image: str, aggro_distance: int, speed: int = 10) -> None:
        super().__init__(x, y, image, aggro_distance)
        self._speed = speed
        self._angle = 0

    def _move(self, tiles) -> None:
        """Moves enemy via small increments in position and stops due to a collision if applicable."""

        initial_x = self.rect.x + self._speed * math.cos(self._angle)
        initial_y = self.rect.y + self._speed * math.sin(self._angle)

        for i in range(1, self._speed + 1):

            self.rect.x = int(initial_x + i * math.cos(self._angle))
            self.rect.y = int(initial_y + i * math.sin(self._angle))

            self._detect_collisions(tiles)


    def _turn(self, angle: int) -> None:
        """Changes the direction in which enemy is facing. Angles are kept between 0 and 2π."""

        self._angle += angle

        if self._angle >= 2 * math.pi:
            self._angle -= 2 * math.pi

        elif self._angle < 0:
            self._angle += 2 * math.pi



    def _detect_collisions(self, tiles) -> None:
        return


class Bat(FlyingEnemy):

    def __init__(self, x: int, y: int, image: str = "assets/entities/bat.png", aggro_distance = config.TILE_SIZE * 20, speed: int = 10) -> None:
        super().__init__(x, y, image, aggro_distance)
        self._speed = speed
        self._angle = 0

        
    def _detect_collisions(self, tiles):

        for tile in tiles:

            if self.rect.colliderect(tile):

                if self.rect.left < tile.right:
                    self.rect.left = tile.right 

                else:
                    self.rect.right = tile.left  

                if self.rect.bottom < tile.top:
                    self.rect.bottom = tile.top 

                else:
                    self.rect.top = tile.bottom

                return
    


class Ghost(FlyingEnemy):

    def __init__(self, x: int, y: int, image: str = "assets/entities/ghost.png", aggro_distance = config.TILE_SIZE * 20, speed: int = 3) -> None:
        super().__init__(x, y, image, aggro_distance)
        self._speed = speed
        self._angle = 0


    def _movement_ai(self, player_rect, tiles):

        vector = (player_rect.x - self.rect.x, player_rect.x - self.rect.x)

        if vector[0] == 0:
            if vector[1] > 0:
                desired_angle = math.pi/2
            else:
                desired_angle = -math.pi/2
        else:
            desired_angle = math.atan(vector[1] / vector[0])

        if desired_angle > self._angle:

            if desired_angle - self._angle > 180:
                self._turn(-0.1)

            else:
                self._turn(0.1)

        else:

            if self._angle - desired_angle > 180:
                self._turn(0.1)

            else:
                self._turn(-0.1)

        self._move(tiles)

        