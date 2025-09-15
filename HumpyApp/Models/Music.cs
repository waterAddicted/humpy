namespace HumpyApp.Models
{
    public class Music
    {
        public int id_music { get; private set; }  
        public string music_name { get; set; }
        public string music_artist { get; set; }
        public double music_duration { get; set; }

        public string music_img_url { get; set; }
    }
}
