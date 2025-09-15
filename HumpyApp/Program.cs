using HumpyApp.Models;
using Microsoft.EntityFrameworkCore;
using HumpyApp.Services;

var builder = WebApplication.CreateBuilder(args);

// Încercăm mai multe opțiuni de server în ordine
var connectionString = builder.Configuration.GetConnectionString("DefaultConnection");
if (string.IsNullOrEmpty(connectionString))
{
    // Fallback pentru cazul în care nu există configurație
    connectionString = "Server=(local)\\SQLEXPRESS;Database=humpy;Trusted_Connection=True;MultipleActiveResultSets=true;TrustServerCertificate=True;";
}

builder.Services.AddDbContext<HumpyAppContext>(options =>
    options.UseSqlServer(connectionString));

builder.Services.AddScoped<HistoryService>();

builder.Services.AddScoped<CustomerService>();

builder.Services.AddScoped<MusicService>();

builder.Services.AddCors(options =>
{
    options.AddPolicy("AllowLocalhost3000", policy =>
    {
        policy.WithOrigins("http://localhost:3000")
              .AllowAnyMethod()
              .AllowAnyHeader();
    });
});

builder.Services.AddControllers();
builder.Services.AddEndpointsApiExplorer();
builder.Services.AddSwaggerGen();

var app = builder.Build();

if (app.Environment.IsDevelopment())
{
    app.UseSwagger();
    app.UseSwaggerUI();
}

app.UseHttpsRedirection();

app.UseCors("AllowLocalhost3000");

app.UseAuthorization();
app.MapControllers();
app.Run();
