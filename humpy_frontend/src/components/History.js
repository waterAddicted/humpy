import { useEffect, useState } from "react";

export default function History({ onClose }) {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const userId = localStorage.getItem("user_id");
    if (!userId) {
      setError("Utilizator neautentificat.");
      setLoading(false);
      return;
    }
    fetch(`https://localhost:7043/api/history/with-music/${userId}`)
      .then((res) => {
        if (!res.ok) throw new Error("Nu există istoric sau eroare la server.");
        return res.json();
      })
      .then((data) => {
        console.log("Fetched history:", data);
        setHistory(data);
        setLoading(false);
      })
      .catch((err) => {
        setError(err.message);
        setLoading(false);
      });
  }, []);

  return (
    <div className="fixed inset-0 flex items-start left-0 z-10">
      <div className="bg-white shadow-2xl rounded-r-2xl mt-24 ml-0 w-96 max-h-[80vh] overflow-y-auto border-r-4 border-blue-600 animate-slideInLeft z-[1000]">
        <div className="flex justify-between items-center p-4 border-b">
          <h2 className="text-lg font-bold text-blue-700">History</h2>
        </div>
        <div className="p-4">
          {loading ? (
            <div className="text-gray-600">Se încarcă...</div>
          ) : error ? (
            <div className="text-red-500">{error}</div>
          ) : history.length === 0 ? (
            <div className="text-gray-500">
              Nu există istoric pentru acest utilizator.
            </div>
          ) : (
            <div className="space-y-4">
              {[...history]
                .sort((a, b) => b.id_history - a.id_history)
                .map((item, idx) => (
                  <div
                    key={item.id_history}
                    className="flex flex-col items-center bg-blue-50 rounded-xl shadow p-4 border border-blue-200"
                  >
                    <div className="text-blue-800 font-semibold text-center mb-2">
                      {item.artist || "Artist necunoscut"}
                    </div>
                    <img
                      src={item.imageUrl || "/logo192.png"}
                      alt={item.title || "Fără titlu"}
                      className="w-24 h-24 object-cover rounded-md mb-2 border"
                    />
                    <div className="text-gray-900 font-bold text-center mb-1">
                      {item.title || "Fără titlu"}
                    </div>
                    {item.history_date && (
                      <div className="text-xs text-gray-500 text-center">
                        {new Date(item.history_date).toLocaleDateString()}
                      </div>
                    )}
                  </div>
                ))}
            </div>
          )}
        </div>
      </div>
      {/* Overlay pentru a închide modalul dacă se apasă în afara lui */}
      <div className="flex-1" onClick={onClose} />
    </div>
  );
}

// Animatie slideInLeft (poate fi adaugata in tailwind.config.js daca nu exista)
// .animate-slideInLeft { animation: slideInLeft 0.3s ease; }
// @keyframes slideInLeft { from { transform: translateX(-100%); opacity: 0; } to { transform: translateX(0); opacity: 1; } }
