import sys
from pydub import AudioSegment

if len(sys.argv) != 2:
    print("Usage: python wavcreate.py <output_file>")
    sys.exit(1)

output_file = sys.argv[1]

# Creează un fișier wav gol de 1 secundă
try:
    silent = AudioSegment.silent(duration=1000)  # 1 secunda de liniște
    silent.export(output_file, format="wav")
    print(f"Created silent wav file: {output_file}")
except Exception as e:
    print(f"Error: {e}")
    sys.exit(2)
