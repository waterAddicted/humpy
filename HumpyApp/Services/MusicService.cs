using HumpyApp.Models;
using Microsoft.EntityFrameworkCore;
using Newtonsoft.Json;
using System.Diagnostics;
using System.Text;
using System.Collections.Generic;
using System.Threading.Tasks;
using System.IO;
using System;

namespace HumpyApp.Services
{
    public class MusicService
    {
        private readonly HumpyAppContext _context;

        public MusicService(HumpyAppContext context)
        {
            _context = context;
        }

        public string RunScript()
        {
            string pythonPath = @"C:\\Program Files\\Python312\\python.exe";
            var appDir = AppContext.BaseDirectory;
            string scriptPath = Path.Combine(appDir, "wavcreate.py");
            string wavPath = Path.Combine(appDir, "rec.wav");

            Console.WriteLine($"[RunScript] Running wavcreate.py at {DateTime.Now} (scriptPath: {scriptPath})");
            if (File.Exists(wavPath))
            {
                var info = new FileInfo(wavPath);
                Console.WriteLine($"[RunScript] rec.wav last modified: {info.LastWriteTime}, size: {info.Length} bytes");
            }
            else
            {
                Console.WriteLine("[RunScript] rec.wav does not exist!");
            }

            ProcessStartInfo start = new ProcessStartInfo
            {
                FileName = pythonPath,
                Arguments = $"\"{scriptPath}\" \"{wavPath}\"",
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                UseShellExecute = false,
                CreateNoWindow = true
            };

            using (Process process = Process.Start(start))
            {
                using (StreamReader reader = process.StandardOutput)
                {
                    string result = reader.ReadToEnd();
                    return result;
                }
            }
        }

        public async Task<object> GetLyrics()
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

                Console.WriteLine($"Răspuns complet primit de la scriptul Python (lyrics_av.py): {output}");

                if (!string.IsNullOrEmpty(error))
                {
                    return new { error = error };
                }

                try
                {
                    var outputObj = JsonConvert.DeserializeObject<dynamic>(output);
                    string recognizedText = outputObj.recognized_text;
                    Console.WriteLine($"Text recunoscut din audio: {recognizedText}");
                    return outputObj;
                }
                catch (Exception ex)
                {
                    return new { error = "Output invalid", raw_output = output, exception = ex.Message };
                }
            }
        }
    }
}