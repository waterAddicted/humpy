import sys
from pydub import AudioSegment

if len(sys.argv) != 3:
    print("Usage: python convert_to_wav.py <input_file> <output_file>")
    sys.exit(1)

input_file = sys.argv[1]
output_file = sys.argv[2]

try:
    audio = AudioSegment.from_file(input_file)
    # Setează sample rate la 44100 Hz, 16-bit, mono
    audio = audio.set_frame_rate(44100).set_channels(1).set_sample_width(2)
    audio.export(output_file, format="wav")
    print(f"Converted {input_file} to {output_file}")
except Exception as e:
    print(f"Error: {e}")
    sys.exit(2)
