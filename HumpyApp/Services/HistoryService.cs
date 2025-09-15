using HumpyApp.Models;
using System;
using System.Collections.Generic;
using System.Linq;
using Microsoft.EntityFrameworkCore;

namespace HumpyApp.Services
{
    public class HistoryService
    {
        private readonly HumpyAppContext _context;

        public HistoryService(HumpyAppContext context)
        {
            _context = context;
        }

        public List<History> GetHistoryByUserId(int id_user)
        {
            return _context.Histories
                .Where(h => h.id_user == id_user)
                .ToList();
        }

        public History AddHistory(History history)
        {
            if (history == null || history.id_user == 0 || history.id_music == 0)
                throw new ArgumentException("Invalid data");

            history.history_date = DateTime.UtcNow;
            _context.Histories.Add(history);
            _context.SaveChanges();
            return history;
        }

        public List<object> GetHistoryWithMusicByUserId(int id_user)
        {
            var history = _context.Histories
                .Where(h => h.id_user == id_user)
                .Include(h => h.Music)
                .OrderByDescending(h => h.history_date)
                .ToList();

            return history.Select(h => new {
                h.id_history,
                h.history_date,
                h.id_music,
                Artist = h.Music?.music_artist,
                Title = h.Music?.music_name,
                ImageUrl = h.Music?.music_img_url
            }).ToList<object>();
        }
    }
}
