import sys
import speech_recognition as sr
import requests
import json
from bs4 import BeautifulSoup

# Ia calea fișierului din argumentul primit de la backend
WAV_FILE_PATH = "D:/HumpyApp/HumpyApp/bin/Debug/net8.0/rec.wav"


def search_lyrics_genius(song_name):
    url = f"https://genius.com/api/search/multi?q={song_name}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
    }
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        data = response.json()
        hits = data["response"]["sections"][0]["hits"]
        if not hits:
            return json.dumps([])
        results = []
        for hit in hits[:3]:
            result = hit["result"]
            results.append({
                "title": result["title"],
                "artist": result["primary_artist"]["name"],
                "lyrics_url": result["url"],
                "image_url": result.get("song_art_image_thumbnail_url", ""),
                "duration": "Unknown"
            })
        return json.dumps(results, indent=4)
    except Exception as e:
        return json.dumps([{"error": str(e)}])


def record_speech_from_wav(wav_file_path):
    recognizer = sr.Recognizer()
    with sr.AudioFile(wav_file_path) as source:
        audio = recognizer.record(source)
    try:
        text = recognizer.recognize_google(audio, language="en-US")
        return text
    except sr.UnknownValueError:
        return None
    except sr.RequestError as e:
        return None


if __name__ == "__main__":
    lyrics_speech = record_speech_from_wav(WAV_FILE_PATH)
    if lyrics_speech:
        # Include textul recunoscut în output
        result_json = search_lyrics_genius(lyrics_speech)
        print(json.dumps({
            "recognized_text": lyrics_speech,
            "results": json.loads(result_json)
        }))
    else:
        print(json.dumps({
            "recognized_text": None,
            "results": [{"error": "Could not recognize speech from audio file."}]
        }))
