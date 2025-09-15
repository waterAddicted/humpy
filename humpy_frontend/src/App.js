import { useState, useRef } from "react";
import Login from "./components/Login";
import LyricsModal from "./components/LyricsModal";
import ListeningIndicator from "./components/ListeningIndicator";
import History from "./components/History";
import Recorder from "recorder-js";

export default function App() {
  const [loginImage, setLoginImage] = useState(
    "/humpy_visuals/login_wait_screen.gif"
  );
  const [backgroundColor, setBackgroundColor] = useState("#587474");
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [lyricsData, setLyricsData] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [showHistory, setShowHistory] = useState(false);
  const mediaRecorderRef = useRef(null);
  const audioChunksRef = useRef([]);
  const audioContext = useRef(null);
  const recorderRef = useRef(null);

  const handleImageClick = async () => {
    if (isAuthenticated && loginImage === "/humpy_visuals/logged.jpg") {
      setLoginImage("/humpy_visuals/listen_humming.gif");
      setIsListening(true);
      setIsLoading(true);

      try {
        audioContext.current = new (window.AudioContext ||
          window.webkitAudioContext)();
        const recorder = new Recorder(audioContext.current, { numChannels: 1 });
        recorderRef.current = recorder;
        const stream = await navigator.mediaDevices.getUserMedia({
          audio: true,
        });
        await recorder.init(stream);
        recorder.start();
        console.log("[FRONTEND] Încep înregistrarea .wav cu Recorder.js...");
        setTimeout(async () => {
          const { blob } = await recorder.stop();
          console.log(
            "[FRONTEND] Înregistrarea s-a oprit. Dimensiune blob .wav:",
            blob.size
          );
          const formData = new FormData();
          formData.append("file", blob, "rec.wav");
          try {
            const uploadResp = await fetch(
              "https://localhost:7043/api/music/upload",
              {
                method: "POST",
                body: formData,
              }
            );
            console.log(
              "[FRONTEND] Status upload:",
              uploadResp.status,
              await uploadResp.text()
            );
          } catch (err) {
            console.error("[FRONTEND] Eroare la upload:", err);
          }
          setTimeout(async () => {
            try {
              const lyricsResponse = await fetch(
                "https://localhost:7043/api/music/get-lyrics"
              );
              const lyrics = await lyricsResponse.json();
              console.log(
                "[FRONTEND] Status lyrics:",
                lyricsResponse.status,
                lyrics
              );
              let data = [];
              if (lyrics.results && Array.isArray(lyrics.results)) {
                data = lyrics.results.map((song) => ({
                  title: song.title,
                  artist: song.artist,
                  lyrics_url: song.lyrics_url,
                  image_url: song.image_url || "/humpy_visuals/logged.jpg",
                  id_music: song.id_music,
                }));
              } else if (lyrics.title && Array.isArray(lyrics.title)) {
                data = lyrics.title.map((title, index) => ({
                  title,
                  artist: lyrics.artist[index],
                  lyrics_url: lyrics.lyrics_url[index],
                  image_url:
                    lyrics.image_url[index] || "/humpy_visuals/logged.jpg",
                  id_music: lyrics.id_music
                    ? lyrics.id_music[index]
                    : undefined,
                }));
              }
              data = data.filter((song) => song.title && song.artist);

              const recognized = lyrics.recognized_text || "";
              const lettersOnly = recognized.replace(/[^a-z]/gi, "");
              const hasGoodLyrics = lettersOnly.length >= 4;

              if (!hasGoodLyrics || data.length === 0) {
                try {
                  const aiResp = await fetch(
                    "https://localhost:7043/api/music/ai/predict"
                  );
                  const aiJson = await aiResp.json();
                  if (aiJson && Array.isArray(aiJson.top_results)) {
                    const main = aiJson.top_results.map((r, idx) => ({
                      id: r.id || r.song || r.title,
                      title: r.title || r.song,
                      artist: r.artist || "AI match",
                      lyrics_url: r.lyrics_url || "",
                      image_url: r.image_url || "/humpy_visuals/logged.jpg",
                      id_music: 0,
                      distance: r.distance,
                      ai: true,
                      source: idx === 1 ? "hum" : "model",
                    }));
                    const extra = Array.isArray(aiJson.model_only_top)
                      ? aiJson.model_only_top
                          .map((r) => ({
                            id: r.id || r.song || r.title,
                            title: r.title || r.song,
                            artist: "AI match",
                            lyrics_url: "",
                            image_url: "/humpy_visuals/logged.jpg",
                            id_music: 0,
                            distance: r.distance,
                            ai: true,
                            source: r.source || "model",
                          }))
                          .filter(
                            (e) =>
                              !main.some(
                                (m) => (m.id || m.title) === (e.id || e.title)
                              )
                          )
                      : [];
                    data = [...main, ...extra].slice(0, 4);
                  }
                } catch (e) {
                  console.error("[FRONTEND] Eroare la predict AI:", e);
                }
              }

              setLyricsData(data);
            } catch (err) {
              console.error("[FRONTEND] Eroare la lyrics:", err);
              setLyricsData([]);
            }
            setShowModal(true);
            setIsLoading(false);
          }, 5000);
        }, 15000);
      } catch (error) {
        console.error("Eroare la înregistrare sau upload:", error);
        setIsLoading(false);
      }
    }
  };

  return (
    <div
      className="flex flex-col justify-center items-center min-h-screen"
      style={{ backgroundColor }}
    >
      {/* Butonul de history în stânga sus, doar când loginImage este logged.jpg */}
      {isAuthenticated && loginImage === "/humpy_visuals/logged.jpg" && (
        <button
          className="fixed top-6 left-6 px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition z-[9999]"
          onClick={() => setShowHistory((prev) => !prev)}
        >
          History
        </button>
      )}

      <div className="relative">
        {loginImage === "/humpy_visuals/logged.jpg" ? (
          <img
            src={loginImage}
            alt="Login Visual"
            className="w-80 h-auto cursor-pointer fixed top-1/2 left-1/2 z-[9999] translate-x-[-50%] translate-y-[-50%]"
            onClick={(e) => {
              if (showHistory) {
                setShowHistory(false);
                setTimeout(() => handleImageClick(e), 100);
              } else {
                handleImageClick(e);
              }
            }}
          />
        ) : (
          <img
            src={loginImage}
            alt="Login Visual"
            className="w-80 h-auto cursor-pointer"
            onClick={handleImageClick}
          />
        )}
        {!isAuthenticated &&
          [
            "/humpy_visuals/login_wait_screen.gif",
            "/humpy_visuals/wt1.jpg",
          ].includes(loginImage.trimStart()) && (
            <div className="absolute inset-0 bg-black opacity-50 w-full h-full z-10"></div>
          )}
      </div>

      <Login
        setIsAuthenticated={setIsAuthenticated}
        setLoginImage={setLoginImage}
        setBackgroundColor={setBackgroundColor}
      />

      {isListening && isLoading && <ListeningIndicator />}

      {showModal && (
        <LyricsModal
          lyricsData={lyricsData}
          onClose={() => {
            setShowModal(false);
            setLoginImage("/humpy_visuals/logged.jpg");
          }}
        />
      )}

      {showHistory && <History onClose={() => setShowHistory(false)} />}

      {/* {showHistory && <History onClose={() => setShowHistory(false)} />} */}
    </div>
  );
}
