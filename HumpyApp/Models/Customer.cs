using System.ComponentModel.DataAnnotations;

namespace HumpyApp.Models
{
    public class Customer
    {
        public int id_user { get; private set; } 
        public string user_email { get; set; }
        [Range(0, 120)]
        public int user_age { get; set; }
        public string user_password { get; set; }
        public int? user_level { get; set; }
    }
}
