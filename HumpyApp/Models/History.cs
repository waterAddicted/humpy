using System;
using System.ComponentModel.DataAnnotations.Schema;

namespace HumpyApp.Models
{
    public class History
    {
        public int id_history { get; set; } // Primary Key
        public int id_user { get; set; }
        public int id_music { get; set; }
        [Column("history_date")]
        public DateTime history_date { get; set; } = DateTime.UtcNow;

        public Customer? Customer { get; set; }
        public Music? Music { get; set; }
    }
}
