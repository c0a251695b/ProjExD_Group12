import os
import sys
import math
from array import array
import pygame as pg

# 実行するディレクトリを変更
os.chdir(os.path.dirname(os.path.abspath(__file__)))

# pygameの初期化
pg.mixer.pre_init(22050, -16, 1, 512, allowedchanges=0)
pg.init()

# 画面サイズ
WIDTH = 800
HEIGHT = 700

# 画面の作成
screen = pg.display.set_mode((WIDTH, HEIGHT))
pg.display.set_caption("Rhythm Tile")

# フレームレートの設定
clock = pg.time.Clock()

# 色の設定
WHITE = (255, 255, 255)
BLACK = (15, 15, 25)
GRAY = (70, 70, 90)
BLUE = (80, 180, 255)
PINK = (255, 100, 180)
YELLOW = (255, 220, 80)

# レーンごとの色
colors = [BLUE, PINK, PINK, BLUE]

# キーボードの初期設定
keys = [pg.K_d, pg.K_f, pg.K_j, pg.K_k]

# レーンの設定
LANE_WIDTH = 120
START_X = 160
LINE_Y = 580

# 曲名、BPM、タイルの配置
songs = [
    ("Song 1", 100, [0, 1, 2, 3, 2, 1, 0, 2] * 4),
    ("Song 2", 140, [0, 2, 1, 3, 1, 2, 3, 0] * 4)
]


def draw_text(text, size, x, y, color=WHITE):
    """文字を画面に表示する"""
    font = pg.font.Font(None, size)
    image = font.render(text, True, color)
    rect = image.get_rect(center=(x, y))
    screen.blit(image, rect)


def draw_background():
    """背景を描画する"""
    screen.fill(BLACK)

    # 背景に縦線を描画
    for x in range(0, WIDTH, 50):
        pg.draw.line(screen, (25, 25, 40), (x, 0), (x, HEIGHT))

    # 背景に横線を描画
    for y in range(0, HEIGHT, 50):
        pg.draw.line(screen, (25, 25, 40), (0, y), (WIDTH, y))


def make_music(bpm, pattern):
    """練習用の音楽を作成する"""
    rate = 22050

    # 1拍分のデータ数を計算
    n = round(rate * 60 / bpm)

    # 最初の4拍はタイルが落下するための待ち時間
    data = array("h", [0]) * (4 * n)

    # レーンごとの音程
    frequencies = [262, 330, 392, 523]

    for lane in pattern:
        freq = frequencies[lane]

        # 音の波形を作成
        for i in range(n):
            wave = math.sin(2 * math.pi * freq * i / rate)
            volume = (1 - i / n) ** 3
            data.append(int(9000 * wave * volume))

    return pg.mixer.Sound(buffer=data)


class Tile:
    """落下するタイルを管理するクラス"""

    def __init__(self, lane, hit_time):
        # タイルが落下するレーン
        self.lane = lane

        # 判定ラインに到達する時間
        self.hit_time = hit_time

        # タイルの横位置
        self.x = START_X + lane * LANE_WIDTH

        # タイルの縦位置
        self.y = 0

    def update(self, elapsed, beat):
        """曲の拍に合わせてタイルを移動する"""
        remaining = self.hit_time - elapsed
        self.y = LINE_Y - remaining * LINE_Y / (beat * 4)

    def draw(self):
        """タイルを描画する"""
        if -30 <= self.y <= HEIGHT:
            pg.draw.rect(
                screen,
                colors[self.lane],
                (self.x + 5, int(self.y) - 15, 110, 30),
                border_radius=5
            )


class ScoreBoard:
    """スコア・コンボ・最大コンボを管理し描画するクラス。"""

    BASE_POINTS: dict[str, int] = {
        "PERFECT": 100,
        "GOOD": 50,
    }

    def __init__(self) -> None:
        """スコアとコンボ状態を初期化する。"""
        self._score: int = 0
        self._combo: int = 0
        self._max_combo: int = 0

    def reset(self) -> None:
        """曲開始時にスコアとコンボをリセットする。"""
        self._score = 0
        self._combo = 0
        self._max_combo = 0

    def get_score(self) -> int:
        """現在のスコアを返す。"""
        return self._score

    def get_combo(self) -> int:
        """現在のコンボ数を返す。"""
        return self._combo

    def get_max_combo(self) -> int:
        """最大コンボ数を返す。"""
        return self._max_combo

    def add_hit(self, judge: str = "GOOD") -> int:
        """タイル成功時のコンボ更新とスコア加算を行い、獲得点を返す。"""
        self._combo += 1
        if self._combo > self._max_combo:
            self._max_combo = self._combo

        # 10コンボごとに倍率を上げる（最大2.0倍）
        multiplier: float = min(1.0 + (self._combo // 10) * 0.1, 2.0)
        base: int = self.BASE_POINTS.get(judge, 50)
        gained: int = int(base * multiplier)
        self._score += gained
        return gained

    def reset_combo(self) -> None:
        """ミス・見逃し時にコンボをリセットする。"""
        self._combo = 0

    def update_from_list(self, judge_score: list[str]) -> None:
        """judge_score に蓄積された判定をすべて取り出して反映する。"""
        while judge_score:
            judge = judge_score.pop(0).upper()
            if judge in self.BASE_POINTS:
              self.add_hit(judge)
            elif judge == "MISS":
              self.reset_combo()


    def draw(self, surface: pg.Surface) -> None:
        """ゲーム画面右上にスコアとコンボを描画する。"""
        font_score = pg.font.Font(None, 36)
        score_img = font_score.render(f"SCORE: {self._score}", True, WHITE)
        surface.blit(score_img, (560, 25))

        combo_color = YELLOW if self._combo >= 10 else WHITE
        combo_img = font_score.render(
            f"COMBO: {self._combo}", True, combo_color
        )
        surface.blit(combo_img, (560, 65))

    def draw_result(self, surface: pg.Surface) -> None:
        """クリア画面用の最終スコア・最大コンボを描画する。"""
        draw_text(f"SCORE : {self._score}", 50, WIDTH // 2, 340, WHITE)
        draw_text(
            f"MAX COMBO : {self._max_combo}", 40, WIDTH // 2, 390, PINK
        )



def draw_lanes():
    """4つのレーンを描画する"""

    for i in range(4):
        x = START_X + i * LANE_WIDTH

        # レーンの背景
        pg.draw.rect(
            screen, (30, 30, 45),
            (x, 0, LANE_WIDTH, HEIGHT)
        )

        # レーンの枠線
        pg.draw.rect(
            screen, GRAY,
            (x, 0, LANE_WIDTH, HEIGHT), 2
        )

        # キーが押されているときに色を変更
        if pg.key.get_pressed()[keys[i]]:
            pg.draw.rect(
                screen, colors[i],
                (x + 3, 600, 114, 90)
            )

        # 対応するキーを表示
        draw_text(
            pg.key.name(keys[i]).upper(),
            40, x + 60, 645
        )

    # 判定ライン
    pg.draw.line(
        screen, YELLOW,
        (START_X, LINE_Y),
        (START_X + 480, LINE_Y), 5
    )


def main():
    """ゲーム全体の処理"""

    # 最初はスタート画面
    scene = "start"

    # 選択中の曲
    song_index = 0

    # キー設定用の番号
    key_index = 0

    # タイルを管理するリスト
    tiles = []
    score_board = ScoreBoard()
    judge_score: list[str] = []
    
    # 音楽と時間の初期設定
    music = None
    start_time = 0
    beat = 0
    elapsed = 0
    hit_until = 0

    while True:
        draw_background()

        # ゲーム開始からの経過時間
        if scene == "game":
            elapsed = pg.time.get_ticks() - start_time

        # イベント処理
        for event in pg.event.get():

            # ウィンドウを閉じる
            if event.type == pg.QUIT:
                pg.quit()
                sys.exit()

            if event.type == pg.KEYDOWN:

                # ESCキーでタイトルに戻る
                if event.key == pg.K_ESCAPE:
                    pg.mixer.stop()
                    scene = "start"
                    continue

                # スタート画面
                if scene == "start":

                    # Enterキーで曲選択
                    if event.key == pg.K_RETURN:
                        scene = "select"

                    # Sキーでキーボード設定
                    elif event.key == pg.K_s:
                        key_index = 0
                        new_keys = []
                        scene = "setting"

                # キーボード設定画面
                elif scene == "setting":

                    # 同じキーの重複を防ぐ
                    if event.key not in new_keys:
                        new_keys.append(event.key)
                        key_index += 1

                    # 4つのキーを設定したら戻る
                    if key_index == 4:
                        keys[:] = new_keys
                        scene = "start"

                # 曲選択画面
                elif scene == "select":

                    # 上下キーで曲を変更
                    if event.key == pg.K_UP:
                        song_index = (song_index - 1) % len(songs)

                    elif event.key == pg.K_DOWN:
                        song_index = (song_index + 1) % len(songs)

                    # Enterキーでゲーム開始
                    elif event.key == pg.K_RETURN:
                        name, bpm, pattern = songs[song_index]
                        judge_score.clear()
                        score_board.reset()


                        # 1拍の時間をミリ秒で計算
                        beat = round(22050 * 60 / bpm) * 1000 / 22050

                        # タイルを作成
                        tiles = []

                        for i, lane in enumerate(pattern):
                            tiles.append(Tile(lane, (i + 4) * beat))

                        # 音楽の作成と再生
                        music = make_music(bpm, pattern)
                        music.play()

                        start_time = pg.time.get_ticks()
                        elapsed = 0
                        hit_until = 0
                        scene = "game"

                # ゲーム画面
                elif scene == "game":

                    if event.key in keys:
                        lane = keys.index(event.key)
                        hit_flag = False

                        # 押したレーンのタイルを確認
                        for tile in tiles:
                        

                            # 判定ラインとの時間差を確認
                            if tile.lane == lane:
                                if abs(tile.hit_time - elapsed) <= 150:

                                    # 成功したタイルを削除
                                    tiles.remove(tile)
                                    hit_until = elapsed + 150
                                    judge_score.append("GOOD")
                                    hit_flag = True
                                    break
                                    
                        # 近くにタイルがない空打ちはMISS扱い
                        if not hit_flag:
                            judge_score.append("MISS")

                # クリア画面
                elif scene == "clear":
                    if event.key == pg.K_RETURN:
                        scene = "start"

        # スタート画面の描画
        if scene == "start":
            draw_text("RHYTHM TILE", 95, 400, 200, BLUE)
            draw_text("ENTER : START", 45, 400, 350)
            draw_text("S : KEY SETTING", 45, 400, 420)

            # 現在のキー設定
            key_text = "   ".join(
                pg.key.name(k).upper() for k in keys
            )
            draw_text(key_text, 40, 400, 550, PINK)

        # キーボード設定画面の描画
        elif scene == "setting":
            draw_text("KEY SETTING", 70, 400, 180, BLUE)
            draw_text(
                f"Press Key : Lane {key_index + 1}",
                45, 400, 330
            )
            draw_text("ESC : BACK", 35, 400, 550)

        # 曲選択画面の描画
        elif scene == "select":
            draw_text("SONG SELECT", 75, 400, 150, BLUE)

            for i, song in enumerate(songs):
                color = YELLOW if i == song_index else WHITE
                draw_text(
                    f"{song[0]}   BPM {song[1]}",
                    45, 400, 300 + i * 80, color
                )

            draw_text("UP / DOWN : SELECT", 35, 400, 520)
            draw_text("ENTER : PLAY", 35, 400, 570)
            draw_text("ESC : BACK", 35, 400, 620)

        # ゲーム画面の描画
        elif scene == "game":
            draw_lanes()

            # タイルの移動と描画
            for tile in tiles[:]:
                tile.update(elapsed, beat)
                tile.draw()

                # 判定時間を過ぎたタイルを削除
                if elapsed > tile.hit_time + 150:
                    tiles.remove(tile)
                    judge_score.append("MISS")

            # 入力成功時の表示
            if elapsed < hit_until:
                draw_text("HIT!", 50, 400, 480, YELLOW)

            # 曲名を表示
            draw_text(songs[song_index][0], 35, 80, 40)
            score_board.update_from_list(judge_score)
            score_board.draw(screen)


            # 曲が終了したらクリア画面へ
            if not tiles and not pg.mixer.get_busy():
                scene = "clear"

        # クリア画面の描画
        elif scene == "clear":
            draw_text("GAME CLEAR!", 90, 400, 270, YELLOW)
            score_board.draw_result(screen)
            draw_text("ENTER : TITLE", 45, 400, 420)

        # 画面の更新
        pg.display.update()

        # 60FPSに設定
        clock.tick(60)


if __name__ == "__main__":
    main()