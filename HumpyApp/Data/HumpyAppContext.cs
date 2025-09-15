using Microsoft.EntityFrameworkCore;

namespace HumpyApp.Models
{
    public class HumpyAppContext : DbContext
    {
        public HumpyAppContext(DbContextOptions<HumpyAppContext> options) : base(options) { }

        public DbSet<Customer> Customer { get; set; }
        public DbSet<Music> Music { get; set; }
        public DbSet<History> Histories { get; set; }

        protected override void OnModelCreating(ModelBuilder modelBuilder)
        {
            modelBuilder.Entity<Customer>().ToTable("Customer");
            modelBuilder.Entity<Music>().ToTable("Music");
            modelBuilder.Entity<History>().ToTable("History");

            modelBuilder.Entity<Customer>()
                .HasKey(c => c.id_user);

            modelBuilder.Entity<Music>()
                .HasKey(m => m.id_music);

            modelBuilder.Entity<History>()
                .HasKey(h => h.id_history);  // Schimbăm cheia primară

            modelBuilder.Entity<History>()
                .HasOne(h => h.Customer)
                .WithMany()
                .HasForeignKey(h => h.id_user)
                .OnDelete(DeleteBehavior.Cascade);

            modelBuilder.Entity<History>()
                .HasOne(h => h.Music)
                .WithMany()
                .HasForeignKey(h => h.id_music)
                .OnDelete(DeleteBehavior.Cascade);

            modelBuilder.Entity<History>()
                .Property(h => h.history_date)
                .HasDefaultValueSql("GETDATE()");  // Data automată
        }
    }
}
