import { useState } from "react";
import FeedbackModal from "./FeedbackModal";

export default function LyricsModal({ lyricsData, onClose }) {
  const [clickedIndex, setClickedIndex] = useState(null);
  const [showFeedback, setShowFeedback] = useState(false);

  const handleSongClick = async (song, index) => {
    const id_user = localStorage.getItem("user_id");
    if (!id_user) {
      alert("Trebuie să fii autentificat pentru a salva în istoric.");
      return;
    }
    setClickedIndex(index);

    let id_music = song.id_music;

    if (!id_music || id_music === 0) {
      try {
        const resp = await fetch("https://localhost:7043/api/music", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            music_name: song.title,
            music_artist: song.artist,
            music_duration: song.duration || 0,
            music_img_url: song.image_url || "",
          }),
        });
        if (!resp.ok) throw new Error("Eroare la adăugarea melodiei.");
        const newMusic = await resp.json();
        id_music = newMusic.id_music;
      } catch (err) {
        alert("Eroare la adăugarea melodiei în baza de date.");
        setClickedIndex(null);
        return;
      }
    }

    try {
      const response = await fetch("https://localhost:7043/api/history", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id_user: parseInt(id_user),
          id_music: id_music,
        }),
      });
      if (!response.ok) throw new Error("Eroare la salvarea în istoric.");
      setTimeout(() => setClickedIndex(null), 800);
      onClose();
    } catch (err) {
      alert("Eroare la salvarea în istoric.");
      setClickedIndex(null);
    }
  };

  return (
    <div className="fixed inset-0 flex justify-center items-center bg-black bg-opacity-50 z-[1000]">
      <div className="bg-gray-900 text-white p-6 rounded-lg shadow-lg w-96 text-left mr-10">
        <h2 className="text-lg font-bold mb-4 text-center">
          Rezultatele căutării:
        </h2>
        <div className="space-y-4">
          {lyricsData.map((song, index) => (
            <div
              key={index}
              className={`flex items-center space-x-4 bg-gray-800 p-3 rounded-lg transition transform duration-150 cursor-pointer hover:scale-105 hover:bg-yellow-100 hover:text-yellow-900 border-2 border-transparent ${
                clickedIndex === index
                  ? "scale-105 bg-yellow-200 border-yellow-400"
                  : ""
              }`}
              onClick={() => handleSongClick(song, index)}
              style={{
                boxShadow:
                  clickedIndex === index ? "0 0 0 2px #facc15" : undefined,
              }}
            >
              <img
                src={song.image_url}
                alt="Album cover"
                className="w-16 h-16 rounded-md"
              />
              <div className="flex-1">
                <p className="font-semibold">{song.artist}</p>
                <p className="text-gray-300">{song.title}</p>
                {song.ai ? (
                  <p className="text-xs text-yellow-400">
                    {(song.source === "hum" && "hum-to-hum") ||
                      (song.source === "adaptive" && "adaptive") ||
                      "AI match"}
                    {" • distance: "}
                    {typeof song.distance === "number"
                      ? song.distance.toFixed(4)
                      : song.distance}
                  </p>
                ) : (
                  <a
                    href={song.lyrics_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-blue-400 underline text-sm"
                    onClick={(e) => e.stopPropagation()}
                  >
                    Link versuri
                  </a>
                )}
              </div>
            </div>
          ))}
        </div>
        <div className="mt-6 grid grid-cols-2 gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 bg-green-500 text-white rounded-md hover:bg-green-600 transition"
          >
            OK
          </button>
          <button
            onClick={() => setShowFeedback(true)}
            className="px-4 py-2 bg-yellow-500 text-white rounded-md hover:bg-yellow-600 transition"
          >
            None of these
          </button>
        </div>
      </div>
      {showFeedback && (
        <FeedbackModal
          onClose={() => setShowFeedback(false)}
          onSubmit={async (songId) => {
            await fetch("https://localhost:7043/api/music/ai/feedback", {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ song_id: songId, weight: 0.8 }),
            });
          }}
          excludeIds={(lyricsData || [])
            .map((s) => s.id || s.song || s.title)
            .filter(Boolean)}
        />
      )}
    </div>
  );
}
