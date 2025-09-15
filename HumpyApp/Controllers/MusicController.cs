using Microsoft.AspNetCore.Mvc;
using HumpyApp.Services;
using System.Threading.Tasks;
using System.IO;
using System.Diagnostics;
using System.Text;
using Newtonsoft.Json;
using System.Collections.Generic;
using Microsoft.EntityFrameworkCore;
using HumpyApp;
using HumpyApp.Models;
using System.Net.Http;
using System;
using System.Linq;
using System.Text.Json.Serialization;

[Route("api/music")]
[ApiController]
public class MusicController : ControllerBase
{
    private readonly MusicService _musicService;
    private readonly HumpyAppContext _context;

    public MusicController(MusicService musicService, HumpyAppContext context)
    {
        _musicService = musicService;
        _context = context;
    }

    [HttpGet("run-script")]
    public IActionResult RunScript()
    {
        try
        {
            var result = _musicService.RunScript();
            return Ok(result);
        }
        catch (System.Exception ex)
        {
            return StatusCode(500, $"Eroare la rularea scriptului: {ex.Message}");
        }
    }

    [HttpGet("get-lyrics")]
    public async Task<IActionResult> GetLyrics()
    {
        string pythonPath = @"C:\\Program Files\\Python312\\python.exe";
        var appDir = AppContext.BaseDirectory;
        string scriptPath = Path.Combine(appDir, "lyrics_av.py");
        string wavPath = Path.Combine(appDir, "rec.wav");

        ProcessStartInfo psi = new ProcessStartInfo
        {
            FileName = pythonPath,
            Arguments = $"\"{scriptPath}\" \"{wavPath}\"",
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8
        };

        using (Process process = new Process { StartInfo = psi })
        {
            process.Start();
            string output = await process.StandardOutput.ReadToEndAsync();
            string error = await process.StandardError.ReadToEndAsync();
            process.WaitForExit();

            if (!string.IsNullOrEmpty(error))
            {
                return BadRequest(new { error = error });
            }

            try
            {
                // output este un obiect cu recognized_text si results (array de obiecte)
                var outputObj = JsonConvert.DeserializeObject<dynamic>(output);
                var results = outputObj.results;

                var titles = new List<string>();
                var artists = new List<string>();
                var lyricsUrls = new List<string>();
                var imageUrls = new List<string>();
                var durations = new List<string>();
                var idMusics = new List<int>();

                foreach (var item in results)
                {
                    // Dacă există eroare, sari peste
                    if (item.error != null) continue;
                    titles.Add((string)item.title);
                    artists.Add((string)item.artist);
                    lyricsUrls.Add((string)item.lyrics_url);
                    imageUrls.Add((string)item.image_url);
                    durations.Add(item.duration != null ? (string)item.duration : "Unknown");
                }

                for (int i = 0; i < titles.Count; i++)
                {
                    var music = await _context.Music
                        .FirstOrDefaultAsync(m =>
                            m.music_name.ToLower().Trim() == titles[i].ToLower().Trim() &&
                            m.music_artist.ToLower().Trim() == artists[i].ToLower().Trim());
                    idMusics.Add(music != null ? music.id_music : 0);
                }

                return Ok(new
                {
                    title = titles,
                    artist = artists,
                    lyrics_url = lyricsUrls,
                    image_url = imageUrls,
                    duration = durations,
                    id_music = idMusics,
                    recognized_text = (string)outputObj.recognized_text
                });
            }
            catch (Exception ex)
            {
                // Try to parse as error object
                try
                {
                    var errorObj = JsonConvert.DeserializeObject<Dictionary<string, object>>(output);
                    return BadRequest(errorObj);
                }
                catch
                {
                    return BadRequest(new { error = "Output invalid", raw_output = output, exception = ex.Message });
                }
            }
        }
    }

    [HttpGet("ai/predict")]
    public IActionResult PredictAI()
    {
        var appDir = AppContext.BaseDirectory;
        // appDir = <project>/bin/Debug/net8.0 → .. → <project>/bin → humpy_ai_model/predict_siamese.py
        string scriptPath = Path.GetFullPath(Path.Combine(appDir, "..", "..", "humpy_ai_model", "predict_siamese.py"));
        string wavPath = Path.Combine(appDir, "rec.wav");

        // Log pentru debugging
        Console.WriteLine("[DEBUG] Script path: " + scriptPath);
        Console.WriteLine("[DEBUG] Working dir: " + appDir);

        var psi = new ProcessStartInfo
        {
            FileName = "py",
            Arguments = $"-3.10 \"{scriptPath}\" \"{wavPath}\"",
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8
        };

        // Reduce TensorFlow noisy logs written to stderr and stabilize CPU kernels
        psi.EnvironmentVariables["TF_CPP_MIN_LOG_LEVEL"] = "2"; // only warnings+errors
        psi.EnvironmentVariables["TF_ENABLE_ONEDNN_OPTS"] = "0"; // avoid different computation order logs

        using (var process = new Process { StartInfo = psi })
        {
            process.Start();
            string output = process.StandardOutput.ReadToEnd();
            string error = process.StandardError.ReadToEnd();
            process.WaitForExit();

            // Many TF info messages are emitted on stderr even on success.
            // Consider the process result successful if exit code == 0, and only
            // return 400 when the process actually failed.
            if (process.ExitCode != 0)
            {
                Console.WriteLine("[AI/Predict] stderr:\n" + error);
                return BadRequest(new { error, exitCode = process.ExitCode });
            }

            // Parse python output { top_results: [...], model_only_top: [...] }
            var py = JsonConvert.DeserializeObject<dynamic>(output);
            var top = py.top_results;
            var modelOnly = py.model_only_top;

            // Map song ids from model to Genius search queries and which hit to take
            var map = new Dictionary<string, (string query, int index)>(StringComparer.OrdinalIgnoreCase)
            {
                { "adel", ("Adele Someone Like You", 0) },
                { "avg", ("Dragged ya down below", 0) },
                { "bmth", ("Bring Me The Horizon Limousine", 0) },
                { "bmth11", ("Bring Me The Horizon Can You Feel My Heart", 0) },
                { "bmth22", ("Bring Me The Horizon House of Wolves", 0) },
                { "charlie", ("Charlie Puth Attention", 0) },
                { "disturbed", ("One more goddamn day", 0) },
                { "ed", ("Ed Sheeran Perfect", 0) },
                { "evanc", ("How can you see into my eyes", 0) },
                { "ifanh", ("Soil The Stillborn", 0) },
                { "inna", ("Inna Deja Vu", 0) },
                { "katy", ("Katy Perry E.T.", 0) },
                { "kygo", ("Kygo Stole The Show", 0) },
                { "lilnasx", ("Lil Nas X Old Town Road", 2) },
                { "lp3", ("I remembered black skies", 0) },
                { "lpark", ("Crawling in my skin", 0) },
                { "miw", ("Motionless In White Catharsis", 0) },
                { "skyfall", ("Adele Skyfall", 0) },
                { "sleeptoken", ("Sleep Token Chokehold", 0) },
                { "summerjam", ("Summer Jam Radio Edit", 0) },
            };

            var http = new HttpClient();
            var final = new List<object>();

            foreach (var item in top)
            {
                try
                {
                    string key = (string)item.song;
                    double distance = (double)item.distance;
                    if (!map.TryGetValue(key, out var q))
                    {
                        // If unmapped, just pass-through the key
                        final.Add(new { title = key, artist = "AI match", lyrics_url = "", image_url = "", distance });
                        continue;
                    }

                    string url = "https://genius.com/api/search/multi?q=" + Uri.EscapeDataString(q.query);
                    var resp = http.GetAsync(url).Result;
                    resp.EnsureSuccessStatusCode();
                    var json = resp.Content.ReadAsStringAsync().Result;
                    dynamic gj = JsonConvert.DeserializeObject(json);
                    var hits = gj.response.sections[0].hits;
                    int idx = q.index;
                    if (hits == null || hits.Count == 0)
                    {
                        final.Add(new { title = q.query, artist = "AI match", lyrics_url = "", image_url = "", distance });
                        continue;
                    }
                    if (idx < 0 || idx >= (int)hits.Count)
                    {
                        idx = 0;
                    }
                    var res = hits[idx].result;
                    string title = (string)res.title;
                    string artist = (string)res.primary_artist.name;
                    string lyricsUrl = (string)res.url;
                    string imageUrl = res.song_art_image_thumbnail_url != null ? (string)res.song_art_image_thumbnail_url : "";

                    final.Add(new { id = key, title, artist, lyrics_url = lyricsUrl, image_url = imageUrl, distance });
                }
                catch (Exception ex)
                {
                    Console.WriteLine("[AI/Predict] Genius mapping error: " + ex.Message);
                    try
                    {
                        // Ensure we still return a placeholder entry
                        string fallbackKey = (string)item.song;
                        double distance = (double)item.distance;
                        final.Add(new { title = fallbackKey, artist = "AI match", lyrics_url = "", image_url = "", distance });
                    }
                    catch { /* ignore */ }
                }
            }

            // Dacă există model_only_top, adaugă toate cele 3 rezultate brute ale modelului la final
            try
            {
                foreach (var item in modelOnly)
                {
                    string mkey = (string)item.song;
                    double mdistance = (double)item.distance;
                    if (final.Any(x => (x as dynamic)?.id == mkey || (x as dynamic)?.title == mkey))
                        continue;
                    final.Add(new { id = mkey, title = mkey, artist = "AI match", lyrics_url = "", image_url = "", distance = mdistance });
                }
            }
            catch { /* optional field */ }

            // Returnează până la 4 rezultate (pot fi 3 dacă lipsesc date)
            if (final.Count > 4)
            {
                final = final.Take(4).ToList<object>();
            }

            return Ok(new { top_results = final });
        }
    }

    public class AiFeedbackRequest
    {
        [JsonPropertyName("song_id")] public string? SongId { get; set; }
        [JsonPropertyName("weight")] public double? Weight { get; set; }
    }

    [HttpPost("ai/feedback")]
    public IActionResult AiFeedback([FromBody] AiFeedbackRequest body)
    {
        // body: { song_id: "bmth", weight: 0.7 }
        // We will update an adaptive embeddings file by moving the song embedding toward current hum embedding
        var appDir = AppContext.BaseDirectory;
        // appDir = <project>/bin/Debug/net8.0 → .. → <project>/bin → humpy_ai_model/predict_siamese.py
        string scriptPath = Path.GetFullPath(Path.Combine(appDir, "..", "..", "humpy_ai_model", "predict_siamese.py"));
        string wavPath = Path.Combine(appDir, "rec.wav");

        if (body == null || string.IsNullOrWhiteSpace(body.SongId))
        {
            return BadRequest(new { error = "Invalid payload: missing song_id" });
        }
        string songId = body.SongId!;
        double weight = body.Weight ?? 0.7; // how strongly to adapt

        // Get current hum embedding
        var psi = new ProcessStartInfo
        {
            FileName = "py",
            Arguments = $"-3.10 \"{scriptPath}\" --dump-emb \"{wavPath}\"",
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            UseShellExecute = false,
            CreateNoWindow = true,
            StandardOutputEncoding = Encoding.UTF8
        };
        psi.EnvironmentVariables["TF_CPP_MIN_LOG_LEVEL"] = "2";
        psi.EnvironmentVariables["TF_ENABLE_ONEDNN_OPTS"] = "0";

        string output;
        using (var process = new Process { StartInfo = psi })
        {
            process.Start();
            output = process.StandardOutput.ReadToEnd();
            var err = process.StandardError.ReadToEnd();
            process.WaitForExit();
            if (process.ExitCode != 0)
            {
                return BadRequest(new { error = err });
            }
        }

        dynamic embObj = JsonConvert.DeserializeObject(output);
        if (embObj.embedding == null)
        {
            return BadRequest(new { error = "No embedding computed" });
        }

        var emb = ((IEnumerable<object>)embObj.embedding).Select(x => Convert.ToSingle(x)).ToArray();

        // Update adaptive_embeds.json
        // Persist adaptive embeddings under: <project>/bin/humpy_ai_model/model/adaptive_embeds.json
        // appDir = <project>/bin/Debug/net8.0 → .. → <project>/bin/Debug → .. → <project>/bin
        var binDir = Path.GetFullPath(Path.Combine(appDir, "..", ".."));
        string adaptivePath = Path.Combine(binDir, "humpy_ai_model", "model", "adaptive_embeds.json");
        var adaptiveDir = Path.GetDirectoryName(adaptivePath);
        if (!Directory.Exists(adaptiveDir)) Directory.CreateDirectory(adaptiveDir!);
        Dictionary<string, float[]> store;
        if (System.IO.File.Exists(adaptivePath))
        {
            var json = System.IO.File.ReadAllText(adaptivePath, Encoding.UTF8);
            store = JsonConvert.DeserializeObject<Dictionary<string, float[]>>(json) ?? new();
        }
        else store = new();

        // Always append under a unique key to accumulate samples, never overwrite
        var uniqueKey = songId + "_" + DateTimeOffset.UtcNow.ToUnixTimeMilliseconds();
        store[uniqueKey] = emb.Select(v => (float)v).ToArray();

        var outJson = JsonConvert.SerializeObject(store, Formatting.Indented);
        System.IO.File.WriteAllText(adaptivePath, outJson, Encoding.UTF8);

        // Append to a JSONL log so history never gets lost
        string logPath = Path.Combine(binDir, "humpy_ai_model", "model", "adaptive_log.jsonl");
        var logEntry = new
        {
            song_id = songId,
            timestamp_utc = DateTime.UtcNow.ToString("o"),
            embedding = emb
        };
        System.IO.File.AppendAllText(logPath, JsonConvert.SerializeObject(logEntry) + "\n", Encoding.UTF8);

        // Also maintain per-song running average statistics to capture typical distance range
        string statsPath = Path.Combine(binDir, "humpy_ai_model", "model", "adaptive_stats.json");
        Dictionary<string, dynamic> stats;
        if (System.IO.File.Exists(statsPath))
        {
            var sjson = System.IO.File.ReadAllText(statsPath, Encoding.UTF8);
            stats = JsonConvert.DeserializeObject<Dictionary<string, dynamic>>(sjson) ?? new();
        }
        else stats = new();

        if (!stats.ContainsKey(songId))
        {
            stats[songId] = new { count = 1, mean = 0.0, M2 = 0.0 };
        }
        else
        {
            // Keep a placeholder so JSON round-trips; we'll compute mean/M2 on predict using distances
            var cur = stats[songId];
            int count = (int)cur.count;
            double mean = (double)cur.mean;
            double M2 = (double)cur.M2;
            // bump count only; actual distance will be incorporated on predict when we know hum_emb
            stats[songId] = new { count = count + 1, mean, M2 };
        }

        System.IO.File.WriteAllText(statsPath, JsonConvert.SerializeObject(stats, Formatting.Indented), Encoding.UTF8);

        return Ok(new { ok = true });
    }

    [HttpGet("ai/options")]
    public IActionResult AiOptions()
    {
        // Reuse same Genius mapping as predict endpoint
        var map = new Dictionary<string, (string query, int index)>(StringComparer.OrdinalIgnoreCase)
        {
            { "adel", ("Adele Someone Like You", 0) },
            { "avg", ("Dragged ya down below", 0) },
            { "bmth", ("Bring Me The Horizon Limousine", 0) },
            { "bmth11", ("Bring Me The Horizon Can You Feel My Heart", 0) },
            { "bmth22", ("Bring Me The Horizon House of Wolves", 0) },
            { "charlie", ("Charlie Puth Attention", 0) },
            { "disturbed", ("One more goddamn day", 0) },
            { "ed", ("Ed Sheeran Perfect", 0) },
            { "evanc", ("How can you see into my eyes", 0) },
            { "ifanh", ("Soil The Stillborn", 0) },
            { "inna", ("Inna Deja Vu", 0) },
            { "katy", ("Katy Perry E.T.", 0) },
            { "kygo", ("Kygo Stole The Show", 0) },
            { "lilnasx", ("Lil Nas X Old Town Road", 2) },
            { "lp3", ("That fate had finally found me", 0) },
            { "lpark", ("Crawling in my skin", 0) },
            { "miw", ("Motionless In White Catharsis", 0) },
            { "skyfall", ("Adele Skyfall", 0) },
            { "sleeptoken", ("Sleep Token Chokehold", 0) },
            { "summerjam", ("Summer Jam Radio Edit", 0) },
        };

        var http = new HttpClient();
        var list = new List<object>();
        foreach (var kv in map)
        {
            try
            {
                string url = "https://genius.com/api/search/multi?q=" + Uri.EscapeDataString(kv.Value.query);
                var resp = http.GetAsync(url).Result;
                resp.EnsureSuccessStatusCode();
                var json = resp.Content.ReadAsStringAsync().Result;
                dynamic gj = JsonConvert.DeserializeObject(json);
                var hits = gj.response.sections[0].hits;
                int idx = kv.Value.index;
                if (hits == null || hits.Count == 0)
                {
                    list.Add(new { id = kv.Key, title = kv.Value.query, artist = "", lyrics_url = "", image_url = "" });
                    continue;
                }
                if (idx < 0 || idx >= (int)hits.Count) idx = 0;
                var res = hits[idx].result;
                string title = (string)res.title;
                string artist = (string)res.primary_artist.name;
                string lyricsUrl = (string)res.url;
                string imageUrl = res.song_art_image_thumbnail_url != null ? (string)res.song_art_image_thumbnail_url : "";
                list.Add(new { id = kv.Key, title, artist, lyrics_url = lyricsUrl, image_url = imageUrl });
            }
            catch
            {
                list.Add(new { id = kv.Key, title = kv.Value.query, artist = "", lyrics_url = "", image_url = "" });
            }
        }

        return Ok(new { options = list });
    }

    

    [HttpPost("upload")]
    public async Task<IActionResult> UploadAudio()
    {
        Console.WriteLine("[BACKEND] A ajuns requestul de upload la backend!");
        Console.WriteLine($"[BACKEND] Număr fișiere primite: {Request.Form.Files.Count}");
        if (Request.Form.Files.Count > 0)
            Console.WriteLine($"[BACKEND] Nume fișier: {Request.Form.Files[0].FileName}, Size: {Request.Form.Files[0].Length}");

        if (Request.Form.Files.Count == 0)
            return BadRequest("Nu a fost trimis niciun fișier.");

        var file = Request.Form.Files[0];
        if (file.Length == 0)
            return BadRequest("Fișierul este gol.");

        var appDir = AppContext.BaseDirectory;
        var wavPath = Path.Combine(appDir, "rec.wav");

        // Salvează fișierul .wav direct
        try
        {
            using (var stream = new FileStream(wavPath, FileMode.Create))
            {
                await file.CopyToAsync(stream);
            }
            Console.WriteLine($"[BACKEND] Fișierul rec.wav a fost salvat la: {wavPath}, size: {new FileInfo(wavPath).Length}");
        }
        catch (Exception ex)
        {
            Console.WriteLine($"[BACKEND] Eroare la salvarea fișierului: {ex.Message}");
            return StatusCode(500, $"Eroare la salvarea fișierului: {ex.Message}");
        }

        if (!System.IO.File.Exists(wavPath) || new FileInfo(wavPath).Length == 0)
        {
            Console.WriteLine("[BACKEND] Fișierul .wav nu a fost salvat corect.");
            return StatusCode(500, "Fișierul .wav nu a fost salvat corect.");
        }

        return Ok("Fișierul .wav a fost încărcat cu succes!");
    }

    [HttpPost]
    public async Task<IActionResult> AddOrGetMusic([FromBody] Music music)
    {
        if (music == null || string.IsNullOrWhiteSpace(music.music_name) || string.IsNullOrWhiteSpace(music.music_artist))
            return BadRequest("Datele melodiei sunt invalide.");

        var existing = await _context.Music.FirstOrDefaultAsync(m =>
            m.music_name.ToLower().Trim() == music.music_name.ToLower().Trim() &&
            m.music_artist.ToLower().Trim() == music.music_artist.ToLower().Trim());

        if (existing != null)
        {
            return Ok(new { id_music = existing.id_music });
        }

        _context.Music.Add(music);
        await _context.SaveChangesAsync();
        return Ok(new { id_music = music.id_music });
    }
}
