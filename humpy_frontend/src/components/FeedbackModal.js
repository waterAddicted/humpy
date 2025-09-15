import { useEffect, useState } from "react";

export default function FeedbackModal({ onClose, onSubmit, excludeIds = [] }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Cerem backendului lista bogată (Genius) pentru toate opțiunile
    fetch("https://localhost:7043/api/music/ai/options")
      .then((r) => r.json())
      .then((json) => {
        const exclude = new Set(excludeIds.map((x) => String(x).toLowerCase()));
        const list = Array.isArray(json?.options)
          ? json.options
              .map((o) => ({
                id: o.id,
                title: o.title,
                artist: o.artist,
                image_url: o.image_url || "/logo192.png",
              }))
              .filter((o) => !exclude.has(String(o.id).toLowerCase()))
          : [];
        setItems(list);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const submit = async (songId) => {
    try {
      await onSubmit(songId);
      onClose();
    } catch (e) {
      alert("Nu s-a putut trimite feedback-ul.");
    }
  };

  return (
    <div className="fixed inset-0 flex justify-center items-center bg-black bg-opacity-50 z-[1100]">
      <div className="bg-white w-[520px] rounded-lg shadow-xl p-4">
        <h3 className="text-lg font-semibold mb-3">
          Selectează melodia corectă
        </h3>
        {loading ? (
          <div className="p-4 text-gray-600">Se încarcă...</div>
        ) : (
          <div className="max-h-[420px] overflow-y-auto space-y-2">
            {items.map((opt) => (
              <button
                key={opt.id}
                className="w-full p-2 rounded-md border hover:bg-green-50 flex items-center gap-3 text-left"
                onClick={() => submit(opt.id)}
              >
                <img
                  src={opt.image_url}
                  alt="cover"
                  className="w-12 h-12 rounded"
                />
                <div>
                  <div className="font-semibold text-gray-800">
                    {opt.artist || opt.title}
                  </div>
                  <div className="text-sm text-gray-500">
                    {opt.artist ? opt.title : ""}
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
        <div className="mt-4 flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-md bg-gray-200 hover:bg-gray-300"
          >
            Închide
          </button>
        </div>
      </div>
    </div>
  );
}
