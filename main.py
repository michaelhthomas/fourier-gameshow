import numpy as np
import librosa as lr
import pygame
from pathlib import Path
import io
from scipy.io import wavfile

def create_transformed_audio(audio_file: str, prec: float):
    y, sr = lr.load(audio_file, duration=15.0, offset=5.0)

    coeffs = np.fft.fft(y)
    coeffs[int(len(coeffs) * prec):] = 0

    return np.fft.ifft(coeffs).real, sr


class Button:
    def __init__(self, x, y, width, height, text, color, text_color=(255, 255, 255)):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.text_color = text_color
        self.hovered = False

    def draw(self, screen, font):
        color = tuple(min(c + 30, 255) for c in self.color) if self.hovered else self.color
        pygame.draw.rect(screen, color, self.rect, border_radius=5)
        pygame.draw.rect(screen, (200, 200, 200), self.rect, 2, border_radius=5)

        text_surf = font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        screen.blit(text_surf, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                return True
        return False


class Slider:
    def __init__(self, x, y, width, height, min_val, max_val, initial_val):
        self.rect = pygame.Rect(x, y, width, height)
        self.min_val = min_val
        self.max_val = max_val
        self.value = initial_val
        self.dragging = False

    def draw(self, screen, font):
        # Draw slider track
        pygame.draw.rect(screen, (100, 100, 100), self.rect, border_radius=3)

        # Draw slider handle
        handle_x = self.rect.x + (self.value - self.min_val) / (self.max_val - self.min_val) * self.rect.width
        handle_rect = pygame.Rect(handle_x - 5, self.rect.y - 5, 10, self.rect.height + 10)
        pygame.draw.rect(screen, (70, 130, 180), handle_rect, border_radius=5)

        # Draw value
        value_text = font.render(f"{self.value}%", True, (255, 255, 255))
        screen.blit(value_text, (self.rect.x + self.rect.width + 10, self.rect.y - 5))

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            handle_x = self.rect.x + (self.value - self.min_val) / (self.max_val - self.min_val) * self.rect.width
            handle_rect = pygame.Rect(handle_x - 5, self.rect.y - 5, 10, self.rect.height + 10)
            if handle_rect.collidepoint(event.pos) or self.rect.collidepoint(event.pos):
                self.dragging = True
                self._update_value(event.pos[0])
        elif event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        elif event.type == pygame.MOUSEMOTION and self.dragging:
            self._update_value(event.pos[0])

    def _update_value(self, mouse_x):
        relative_x = max(0, min(mouse_x - self.rect.x, self.rect.width))
        self.value = int(self.min_val + (relative_x / self.rect.width) * (self.max_val - self.min_val))


class Dropdown:
    def __init__(self, x, y, width, height, options):
        self.rect = pygame.Rect(x, y, width, height)
        self.options = options
        self.selected = 0 if options else -1
        self.expanded = False
        self.option_rects = []

    def draw(self, screen, font):
        # Draw main box
        pygame.draw.rect(screen, (60, 60, 60), self.rect, border_radius=5)
        pygame.draw.rect(screen, (200, 200, 200), self.rect, 2, border_radius=5)

        # Draw selected option or placeholder
        if self.selected >= 0 and self.selected < len(self.options):
            text = self.options[self.selected]
        else:
            text = "No audio files"

        text_surf = font.render(text if len(text) < 25 else text[:22] + "...", True, (255, 255, 255))
        screen.blit(text_surf, (self.rect.x + 10, self.rect.y + 8))

        # Draw dropdown arrow
        arrow_points = [
            (self.rect.right - 20, self.rect.centery - 5),
            (self.rect.right - 10, self.rect.centery + 5),
            (self.rect.right - 30, self.rect.centery + 5)
        ]
        pygame.draw.polygon(screen, (255, 255, 255), arrow_points)

        # Draw options if expanded
        if self.expanded:
            self.option_rects = []
            for i, option in enumerate(self.options):
                opt_rect = pygame.Rect(self.rect.x, self.rect.y + self.rect.height + i * 30,
                                      self.rect.width, 30)
                self.option_rects.append(opt_rect)

                color = (80, 80, 80) if i == self.selected else (50, 50, 50)
                pygame.draw.rect(screen, color, opt_rect)
                pygame.draw.rect(screen, (200, 200, 200), opt_rect, 1)

                opt_text = option if len(option) < 25 else option[:22] + "..."
                text_surf = font.render(opt_text, True, (255, 255, 255))
                screen.blit(text_surf, (opt_rect.x + 10, opt_rect.y + 7))

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.expanded = not self.expanded
                return True
            elif self.expanded:
                for i, opt_rect in enumerate(self.option_rects):
                    if opt_rect.collidepoint(event.pos):
                        self.selected = i
                        self.expanded = False
                        return True
                self.expanded = False
                return True
        return False

    def get_selected(self):
        if self.selected >= 0 and self.selected < len(self.options):
            return self.options[self.selected]
        return None


class AudioVisualizer:
    def __init__(self, x, y, width, height):
        self.rect = pygame.Rect(x, y, width, height)
        self.waveform_data = None
        self.play_position = 0

    def set_audio(self, audio_data):
        self.waveform_data = audio_data
        self.play_position = 0

    def update_position(self, position):
        self.play_position = position

    def draw(self, screen):
        # Draw background
        pygame.draw.rect(screen, (30, 30, 30), self.rect, border_radius=5)
        pygame.draw.rect(screen, (100, 100, 100), self.rect, 2, border_radius=5)

        if self.waveform_data is None or len(self.waveform_data) == 0:
            return

        # Downsample for visualization
        samples_per_pixel = max(1, len(self.waveform_data) // self.rect.width)
        downsampled = []

        for i in range(0, len(self.waveform_data), samples_per_pixel):
            chunk = self.waveform_data[i:i + samples_per_pixel]
            if len(chunk) > 0:
                downsampled.append(np.mean(chunk))

        if len(downsampled) == 0:
            return

        # Normalize
        max_val = max(abs(np.max(downsampled)), abs(np.min(downsampled)))
        if max_val > 0:
            downsampled = [d / max_val for d in downsampled]

        # Draw waveform
        center_y = self.rect.centery
        for i, value in enumerate(downsampled[:self.rect.width]):
            x = self.rect.x + i
            height = int(value * (self.rect.height / 2) * 0.9)

            # Determine color based on play position
            if self.play_position > 0:
                progress = self.play_position / len(self.waveform_data)
                if i / len(downsampled) < progress:
                    color = (70, 180, 130)  # Played portion (green)
                else:
                    color = (70, 130, 180)  # Unplayed portion (blue)
            else:
                color = (70, 130, 180)

            pygame.draw.line(screen, color, (x, center_y - height), (x, center_y + height), 1)


def main():
    pygame.init()
    pygame.mixer.init(frequency=22050, size=-16, channels=1)

    # Screen setup
    WIDTH, HEIGHT = 1200, 700
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Fourier Transform Game")

    # Fonts
    font = pygame.font.Font(None, 20)
    title_font = pygame.font.Font(None, 28)
    small_font = pygame.font.Font(None, 18)

    # Get audio files
    audio_folder = Path("audio")
    audio_files = []
    if audio_folder.exists():
        audio_files = [f.name for f in audio_folder.iterdir()
                      if f.suffix.lower() in ['.mp3', '.wav', '.ogg', '.flac']]

    # Layout constants
    SIDEBAR_WIDTH = 280
    SIDEBAR_X = WIDTH - SIDEBAR_WIDTH - 20
    VISUALIZER_WIDTH = SIDEBAR_X - 60

    # Visualizer - Front and Center
    visualizer = AudioVisualizer(30, 30, VISUALIZER_WIDTH, 640)

    # UI Components - Right Sidebar
    dropdown = Dropdown(SIDEBAR_X, 120, SIDEBAR_WIDTH, 35, audio_files)
    precision_slider = Slider(SIDEBAR_X, 220, SIDEBAR_WIDTH - 60, 8, 0, 100, 1)
    process_button = Button(SIDEBAR_X, 270, SIDEBAR_WIDTH, 35, "Process", (70, 130, 180))
    play_button = Button(SIDEBAR_X, 330, SIDEBAR_WIDTH, 35, "Play", (50, 150, 50))
    stop_button = Button(SIDEBAR_X, 375, SIDEBAR_WIDTH, 35, "Stop", (180, 50, 50))

    # State
    transformed_audio = None
    sample_rate = None
    playing = False
    clock = pygame.time.Clock()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            # Handle dropdown first - if it consumes the event, skip other handlers
            if dropdown.handle_event(event):
                continue

            precision_slider.handle_event(event)

            if process_button.handle_event(event):
                selected_file = dropdown.get_selected()
                if selected_file:
                    try:
                        file_path = audio_folder / selected_file
                        prec = precision_slider.value / 100.0
                        transformed_audio, sample_rate = create_transformed_audio(str(file_path), prec)
                        visualizer.set_audio(transformed_audio)
                        playing = False
                        pygame.mixer.music.stop()
                    except Exception as e:
                        print(f"Error processing audio: {e}")

            if play_button.handle_event(event):
                if transformed_audio is not None and not playing:
                    try:
                        # Convert to bytes for pygame
                        audio_int16 = (transformed_audio * 32767).astype(np.int16)

                        # Create WAV file in memory
                        byte_io = io.BytesIO()
                        wavfile.write(byte_io, sample_rate, audio_int16)
                        byte_io.seek(0)

                        # Play using pygame
                        pygame.mixer.music.load(byte_io)
                        pygame.mixer.music.play()
                        playing = True
                    except Exception as e:
                        print(f"Error playing audio: {e}")

            if stop_button.handle_event(event):
                pygame.mixer.music.stop()
                playing = False
                visualizer.update_position(0)

        # Update visualizer position if playing
        if playing and transformed_audio is not None:
            if pygame.mixer.music.get_busy():
                # Estimate position based on time
                pos = pygame.mixer.music.get_pos() / 1000.0  # Convert to seconds
                sample_position = int(pos * sample_rate)
                visualizer.update_position(sample_position)
            else:
                playing = False
                visualizer.update_position(0)

        # Draw
        screen.fill((20, 20, 20))

        # Draw sidebar background
        sidebar_rect = pygame.Rect(SIDEBAR_X - 15, 0, SIDEBAR_WIDTH + 35, HEIGHT)
        pygame.draw.rect(screen, (30, 30, 30), sidebar_rect)

        # Visualizer
        visualizer.draw(screen)

        # Sidebar title
        sidebar_title = title_font.render("Controls", True, (200, 200, 200))
        screen.blit(sidebar_title, (SIDEBAR_X, 50))

        # Sidebar labels
        file_label = small_font.render("Audio File:", True, (180, 180, 180))
        screen.blit(file_label, (SIDEBAR_X, 100))

        precision_label = small_font.render("Precision:", True, (180, 180, 180))
        screen.blit(precision_label, (SIDEBAR_X, 200))

        # Components
        precision_slider.draw(screen, small_font)
        dropdown.draw(screen, small_font)
        process_button.draw(screen, font)
        play_button.draw(screen, font)
        stop_button.draw(screen, font)

        # Status text in sidebar
        if transformed_audio is not None:
            status = "Ready to play" if not playing else "Playing..."
            status_color = (50, 200, 50) if not playing else (50, 200, 250)
        else:
            status = "Select file & process"
            status_color = (200, 200, 80)
        status_text = small_font.render(status, True, status_color)
        screen.blit(status_text, (SIDEBAR_X, 430))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
