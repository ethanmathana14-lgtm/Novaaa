
import json
import threading
import urllib.request
import urllib.error

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget


# ==========================================
# CONFIGURATION
# ==========================================

API_URL = "http://127.0.0.1:8080/v1/chat/completions"

SYSTEM_PROMPT = (
    "You are Nova, a helpful, intelligent AI assistant. "
    "Explain things clearly, solve maths step by step, "
    "and give useful advice. Be friendly and accurate."
)

MODES = {
    "Fast": 96,
    "Balanced": 180,
    "Detailed": 320
}

Window.clearcolor = (0.035, 0.043, 0.065, 1)


# ==========================================
# MESSAGE BUBBLE
# ==========================================

class MessageBubble(BoxLayout):

    def __init__(self, message, is_user=False, **kwargs):
        super().__init__(**kwargs)

        self.orientation = "vertical"
        self.padding = (dp(14), dp(11))
        self.size_hint = (0.86, None)
        self.height = dp(55)

        if is_user:
            bg = (0.20, 0.32, 0.55, 1)
            text_color = (1, 1, 1, 1)
        else:
            bg = (0.105, 0.125, 0.17, 1)
            text_color = (0.91, 0.93, 0.97, 1)

        with self.canvas.before:
            Color(*bg)
            self.shape = RoundedRectangle(
                pos=self.pos,
                size=self.size,
                radius=[dp(16)]
            )

        self.bind(
            pos=self.update_shape,
            size=self.update_shape
        )

        self.label = Label(
            text=message,
            color=text_color,
            font_size=dp(15),
            halign="left",
            valign="top",
            size_hint_y=None
        )

        self.label.bind(
            texture_size=self.update_height
        )

        self.bind(
            width=self.update_text_width
        )

        self.add_widget(self.label)

    def update_shape(self, *args):
        self.shape.pos = self.pos
        self.shape.size = self.size

    def update_text_width(self, *args):
        self.label.text_size = (
            max(dp(40), self.width - dp(28)),
            None
        )

    def update_height(self, *args):
        self.label.height = self.label.texture_size[1]
        self.height = self.label.height + dp(22)


# ==========================================
# NOVA APP
# ==========================================

class NovaApp(App):

    def build(self):

        self.title = "NOVA AI"

        self.history = []
        self.busy = False
        self.mode = "Balanced"
        self.thinking_row = None

        root = BoxLayout(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(9)
        )

        # HEADER

        header = BoxLayout(
            size_hint_y=None,
            height=dp(58),
            spacing=dp(8)
        )

        title_box = BoxLayout(
            orientation="vertical"
        )

        title = Label(
            text="[b]N O V A[/b]",
            markup=True,
            font_size=dp(23),
            color=(0.55, 0.72, 1, 1),
            halign="left",
            valign="middle"
        )

        title.bind(
            size=lambda obj, val:
            setattr(obj, "text_size", val)
        )

        subtitle = Label(
            text="YOUR PERSONAL AI",
            font_size=dp(9),
            color=(0.55, 0.60, 0.70, 1),
            halign="left",
            valign="middle"
        )

        subtitle.bind(
            size=lambda obj, val:
            setattr(obj, "text_size", val)
        )

        title_box.add_widget(title)
        title_box.add_widget(subtitle)

        self.status = Label(
            text="● OFFLINE",
            font_size=dp(11),
            color=(1, 0.55, 0.55, 1),
            size_hint_x=None,
            width=dp(85)
        )

        header.add_widget(title_box)
        header.add_widget(self.status)

        root.add_widget(header)

        # TOOLBAR

        toolbar = BoxLayout(
            size_hint_y=None,
            height=dp(42),
            spacing=dp(7)
        )

        self.mode_button = self.make_button(
            "Balanced",
            (0.16, 0.23, 0.37, 1)
        )

        self.mode_button.bind(
            on_release=self.change_mode
        )

        new_button = self.make_button(
            "＋ New Chat",
            (0.15, 0.19, 0.27, 1)
        )

        new_button.bind(
            on_release=self.new_chat
        )

        check_button = self.make_button(
            "↻ Check",
            (0.15, 0.19, 0.27, 1)
        )

        check_button.bind(
            on_release=self.check_server
        )

        toolbar.add_widget(self.mode_button)
        toolbar.add_widget(new_button)
        toolbar.add_widget(check_button)

        root.add_widget(toolbar)

        # CHAT AREA

        self.scroll = ScrollView(
            do_scroll_x=False,
            bar_width=dp(3),
            scroll_type=["bars", "content"]
        )

        self.messages = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            size_hint_y=None,
            padding=(0, dp(8), 0, dp(12))
        )

        self.messages.bind(
            minimum_height=
            self.messages.setter("height")
        )

        self.scroll.add_widget(self.messages)

        root.add_widget(self.scroll)

        self.add_message(
            "Nova",
            "Hey! I'm Nova, your personal AI assistant. "
            "Ask me anything. Make sure your local AI "
            "server is running in Termux."
        )

        # COMPOSER

        composer = BoxLayout(
            size_hint_y=None,
            height=dp(56),
            spacing=dp(8)
        )

        self.input_box = TextInput(
            hint_text="Message Nova...",
            multiline=False,
            font_size=dp(15),
            foreground_color=(1, 1, 1, 1),
            hint_text_color=(0.55, 0.59, 0.68, 1),
            background_normal="",
            background_active="",
            background_color=(0.105, 0.125, 0.17, 1),
            cursor_color=(0.55, 0.72, 1, 1),
            padding=(dp(14), dp(17)),
            write_tab=False
        )

        self.input_box.bind(
            on_text_validate=self.send_message
        )

        self.send_button = self.make_button(
            "➤",
            (0.25, 0.43, 0.75, 1)
        )

        self.send_button.size_hint_x = None
        self.send_button.width = dp(58)

        self.send_button.bind(
            on_release=self.send_message
        )

        composer.add_widget(self.input_box)
        composer.add_widget(self.send_button)

        root.add_widget(composer)

        # FOOTER

        footer = Label(
            text="LOCAL AI  •  POWERED BY QWEN",
            size_hint_y=None,
            height=dp(19),
            font_size=dp(9),
            color=(0.43, 0.48, 0.58, 1)
        )

        root.add_widget(footer)

        return root

    # ======================================
    # BUTTON HELPER
    # ======================================

    def make_button(self, text, color):

        return Button(
            text=text,
            font_size=dp(12),
            color=(1, 1, 1, 1),
            background_normal="",
            background_down="",
            background_color=color,
            bold=True
        )

    # ======================================
    # ADD MESSAGE
    # ======================================

    def add_message(self, sender, message):

        is_user = sender == "You"

        row = BoxLayout(
            size_hint_y=None,
            height=dp(65)
        )

        bubble = MessageBubble(
            message,
            is_user=is_user
        )

        if is_user:
            row.add_widget(Widget())
            row.add_widget(bubble)
        else:
            row.add_widget(bubble)
            row.add_widget(Widget())

        bubble.bind(
            height=lambda obj, value:
            setattr(row, "height", value + dp(5))
        )

        self.messages.add_widget(row)

        Clock.schedule_once(
            lambda dt:
            setattr(self.scroll, "scroll_y", 0),
            0.15
        )

        return row

    # ======================================
    # STATUS
    # ======================================

    def set_status(self, text, color):

        self.status.text = text
        self.status.color = color

    # ======================================
    # CHANGE MODE
    # ======================================

    def change_mode(self, instance):

        names = list(MODES.keys())

        index = names.index(self.mode)

        self.mode = names[
            (index + 1) % len(names)
        ]

        self.mode_button.text = self.mode

    # ======================================
    # CHECK SERVER
    # ======================================

    def check_server(self, instance):

        self.set_status(
            "● CHECKING",
            (1, 0.8, 0.35, 1)
        )

        threading.Thread(
            target=self.connection_worker,
            daemon=True
        ).start()

    def connection_worker(self):

        try:

            request = urllib.request.Request(
                "http://127.0.0.1:8080/v1/models"
            )

            with urllib.request.urlopen(
                request,
                timeout=8
            ) as response:

                response.read()

            Clock.schedule_once(
                lambda dt:
                self.set_status(
                    "● ONLINE",
                    (0.35, 0.9, 0.60, 1)
                )
            )

        except Exception as error:

            message = str(error)

            Clock.schedule_once(
                lambda dt:
                self.connection_failed(message)
            )

    def connection_failed(self, error):

        self.set_status(
            "● OFFLINE",
            (1, 0.45, 0.45, 1)
        )

        self.add_message(
            "Nova",
            "I couldn't connect to your local server.\n\n"
            "Check that llama-server is running in Termux "
            "on port 8080.\n\n"
            "Technical error: " + error
        )

    # ======================================
    # SEND MESSAGE
    # ======================================

    def send_message(self, instance=None):

        if self.busy:
            return

        question = self.input_box.text.strip()

        if not question:
            return

        self.input_box.text = ""

        self.add_message("You", question)

        self.history.append({
            "role": "user",
            "content": question
        })

        self.busy = True

        self.send_button.disabled = True
        self.send_button.text = "..."

        self.thinking_row = self.add_message(
            "Nova",
            "Thinking..."
        )

        messages = [
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            }
        ]

        messages.extend(
            self.history[-12:]
        )

        token_limit = MODES[self.mode]

        threading.Thread(
            target=self.request_worker,
            args=(messages, token_limit),
            daemon=True
        ).start()

    # ======================================
    # AI REQUEST
    # ======================================

    def request_worker(self, messages, token_limit):

        try:

            payload = {
                "messages": messages,
                "max_tokens": token_limit,
                "temperature": 0.7
            }

            data = json.dumps(
                payload
            ).encode("utf-8")

            request = urllib.request.Request(
                API_URL,
                data=data,
                headers={
                    "Content-Type": "application/json"
                },
                method="POST"
            )

            with urllib.request.urlopen(
                request,
                timeout=240
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            answer = (
                result["choices"][0]["message"]["content"]
            )

            if not answer:
                answer = "I received an empty response."

            Clock.schedule_once(
                lambda dt:
                self.finish_response(answer)
            )

        except Exception as error:

            message = str(error)

            Clock.schedule_once(
                lambda dt:
                self.finish_response(
                    "I couldn't get a response.\n\n"
                    "Error: " + message
                )
            )

    # ======================================
    # FINISH RESPONSE
    # ======================================

    def finish_response(self, answer):

        if self.thinking_row is not None:

            if self.thinking_row.parent:

                self.messages.remove_widget(
                    self.thinking_row
                )

            self.thinking_row = None

        self.add_message("Nova", answer)

        self.history.append({
            "role": "assistant",
            "content": answer
        })

        self.busy = False

        self.send_button.disabled = False
        self.send_button.text = "➤"

        self.set_status(
            "● ONLINE",
            (0.35, 0.9, 0.60, 1)
        )

    # ======================================
    # NEW CHAT
    # ======================================

    def new_chat(self, instance):

        if self.busy:
            return

        self.history = []

        self.messages.clear_widgets()

        self.add_message(
            "Nova",
            "New conversation started. What would you like "
            "to talk about?"
        )


# ==========================================
# START
# ==========================================

if __name__ == "__main__":
    NovaApp().run()
