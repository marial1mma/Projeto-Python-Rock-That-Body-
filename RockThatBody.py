from rich.console import Console
from time import sleep

console = Console()

def type_line(text, char_delay=0.05):
    for char in text:
        console.print(char, end='', style="bold green", soft_wrap=True)
        sleep(char_delay)
    print()  # quebra de linha após a frase

def printLyrics():
    lines = [
        ("I wanna da-", 0.06),
        ("I wanna dance in the lights", 0.05),
        ("I wanna ro-", 0.07),
        ("I wanna rock your body", 0.08),
        ("I wanna go", 0.08),
        ("I wanna go for a ride", 0.068),
        ("Hop in the music and", 0.07),
        ("Rock your body", 0.08),
        ("Rock that body", 0.069),
        ("Come on, come on", 0.035),
        ("Rock that body", 0.05),
        ("Rock your body", 0.03),
        ("Rock that body", 0.049),
        ("Come on, come on", 0.035),
        ("Rock that body", 0.08),
    ]

    for line, char_delay in lines:
        type_line(line, char_delay)
        sleep(0.5)

if __name__ == "__main__":
    printLyrics()