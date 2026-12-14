import math
from dataclasses import field

import flet as ft


@ft.control
class CalcButton(ft.Button):
    expand: int = field(default_factory=lambda: 1)

@ft.control
class DigitButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.WHITE_24
    color: ft.Colors = ft.Colors.WHITE

@ft.control
class ActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.ORANGE
    color: ft.Colors = ft.Colors.WHITE

@ft.control
class ExtraActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.BLUE_GREY_100
    color: ft.Colors = ft.Colors.BLACK

SCI_FONT_SIZE = 14

@ft.control
class SciButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.BLUE_GREY_800
    color: ft.Colors = ft.Colors.WHITE
    style: ft.ButtonStyle = field(
        default_factory=lambda: ft.ButtonStyle(
            text_style=ft.TextStyle(size=SCI_FONT_SIZE),
            padding=ft.Padding.symmetric(horizontal=2, vertical=12)
        )
    )

SCI_UNARY = (
    'sin', 'cos', 'tan', 'ln', 'log', '√',
    'x²', '1/x', 'n!', '10^x', 'e^x', 'π', 'e',
)

@ft.control
class CalcApp(ft.Container):
    def init(self):
        self.reset()
        self.is_degree = True
        self.normal_width = 350
        self.sci_width = 420
        self.width = self.normal_width
        self.bgcolor = ft.Colors.BLACK
        self.border_radius = ft.BorderRadius.all(20)
        self.padding = 20
        self.result = ft.Text(value="0", size=20, color=ft.Colors.WHITE)

        self.sci_toggle = SciButton(content="科学: OFF", on_click=self.toggle_scientific)
        self.angle_btn = SciButton(content="DEG", on_click=self.toggle_angle)

        self.sci_panel = ft.Column(
            visible=False,
            controls=[
                ft.Row(
                    controls=[
                        SciButton(content="sin", on_click=self.button_clicked),
                        SciButton(content="cos", on_click=self.button_clicked),
                        SciButton(content="tan", on_click=self.button_clicked),
                        SciButton(content="π", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        SciButton(content="ln", on_click=self.button_clicked),
                        SciButton(content="log", on_click=self.button_clicked),
                        SciButton(content="√", on_click=self.button_clicked),
                        SciButton(content="e", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        SciButton(content="x²", on_click=self.button_clicked),
                        SciButton(content="x^y", on_click=self.button_clicked),
                        SciButton(content="1/x", on_click=self.button_clicked),
                        SciButton(content="n!", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        SciButton(content="10^x", on_click=self.button_clicked),
                        SciButton(content="e^x", on_click=self.button_clicked),
                        self.angle_btn,
                    ]
                ),
            ],
        )

        self.content = ft.Column(
            controls=[
                ft.Row(controls=[self.result], alignment=ft.MainAxisAlignment.END),
                ft.Row(controls=[self.sci_toggle]),
                self.sci_panel,
                ft.Row(
                    controls=[
                        ExtraActionButton(content="AC", on_click=self.button_clicked),
                        ExtraActionButton(content="+/-", on_click=self.button_clicked),
                        ExtraActionButton(content="%", on_click=self.button_clicked),
                        ActionButton(content="/", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        DigitButton(content="7", on_click=self.button_clicked),
                        DigitButton(content="8", on_click=self.button_clicked),
                        DigitButton(content="9", on_click=self.button_clicked),
                        ActionButton(content="*", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        DigitButton(content="4", on_click=self.button_clicked),
                        DigitButton(content="5", on_click=self.button_clicked),
                        DigitButton(content="6", on_click=self.button_clicked),
                        ActionButton(content="-", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        DigitButton(content="1", on_click=self.button_clicked),
                        DigitButton(content="2", on_click=self.button_clicked),
                        DigitButton(content="3", on_click=self.button_clicked),
                        ActionButton(content="+", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        DigitButton(content="0", expand=2, on_click=self.button_clicked),
                        DigitButton(content=".", on_click=self.button_clicked),
                        ActionButton(content="=", on_click=self.button_clicked),
                    ]
                ),
            ]
        )

    def toggle_scientific(self, e):
        self.sci_panel.visible = not self.sci_panel.visible
        self.sci_toggle.content = "科学: ON" if self.sci_panel.visible else "科学: OFF"
        self.width = self.sci_width if self.sci_panel.visible else self.normal_width
        self.update()

    def toggle_angle(self, e):
        self.is_degree = not self.is_degree
        self.angle_btn.content = "DEG" if self.is_degree else "RAD"
        self.update()

    def button_clicked(self, e):
        data = e.control.content
        print(f"Button clicked with data = {data}")

        if self.result.value == 'Error' or data == 'AC':
            self.result.value = '0'
            self.reset()

        elif data in ('1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '.'):
            if self.result.value == '0' or self.new_operand:
                self.result.value = data
                self.new_operand = False
            else:
                self.result.value = self.result.value + data

        elif data in ('+', '-', '*', '/', 'x^y'):
            op = '^' if data == 'x^y' else data
            self.result.value = self.calculate(
                self.operand1, float(self.result.value), self.operator
            )
            self.operator = op

            if self.result.value == 'Error':
                self.operand1 = '0'
            else:
                self.operand1 = float(self.result.value)
            self.new_operand = True

        elif data == '=':
            self.result.value = self.calculate(
                self.operand1, float(self.result.value), self.operator
            )
            self.reset()

        elif data == '%':
            self.result.value = float(self.result.value) / 100
            self.reset()

        elif data == '+/-':
            if float(self.result.value) > 0:
                self.result.value = '-' + str(self.result.value)
            elif float(self.result.value) < 0:
                self.result.value = str(
                    self.format_number(abs(float(self.result.value)))
                )

        elif data in SCI_UNARY:
            self.result.value = self.scientific(data, float(self.result.value))
            self.new_operand = True

        self.update()

    def scientific(self, func, x):
        """単項の科学関数を計算する。定義域外などは 'Error' を返す。"""
        try:
            if func == 'π':
                r = math.pi
            elif func == 'e':
                r = math.e
            elif func in ('sin', 'cos', 'tan'):
                rad = math.radians(x) if self.is_degree else x
                if func == 'tan' and abs(math.cos(rad)) < 1e-12:
                    return "Error"
                r = getattr(math, func)(rad)
            elif func == 'ln':
                if x <= 0:
                    return "Error"
                r = math.log(x)
            elif func == 'log':
                if x <= 0:
                    return "Error"
                r = math.log10(x)
            elif func == '√':
                if x < 0:
                    return "Error"
                r = math.sqrt(x)
            elif func == 'x²':
                r = x ** 2
            elif func == '1/x':
                if x == 0:
                    return "Error"
                r = 1 / x
            elif func == 'n!':
                if x < 0 or x % 1 != 0 or x > 170:
                    return "Error"
                r = math.factorial(int(x))
            elif func == '10^x':
                r = 10 ** x
            elif func == 'e^x':
                r = math.exp(x)
            else:
                return "Error"
        except (ValueError, OverflowError):
            return "Error"

        return self.clean_result(r)

    def clean_result(self, num):
        if isinstance(num, complex) or math.isinf(num) or math.isnan(num):
            return "Error"
        return str(self.format_number(round(num, 10)))

    def format_number(self, num):
        if num % 1 == 0:
            return int(num)
        else:
            return num

    def calculate(self, operand1, operand2, operator):
        if operator == "+":
            return self.format_number(operand1 + operand2)

        elif operator == "-":
            return self.format_number(operand1 - operand2)

        elif operator == "*":
            return self.format_number(operand1 * operand2)

        elif operator == "/":
            if operand2 == 0:
                return "Error"
            else:
                return self.format_number(operand1 / operand2)

        elif operator == "^":
            try:
                result = operand1 ** operand2
            except (ZeroDivisionError, OverflowError):
                return "Error"
            if isinstance(result, complex):
                return "Error"
            return self.format_number(result)

    def reset(self):
        self.operator = '+'
        self.operand1 = 0
        self.new_operand = True


def main(page: ft.Page):
    page.title = "Appleの電卓のパクリ"

    calc = CalcApp()

    page.add(calc)


if __name__ == "__main__":
    ft.run(main)
