using Microsoft.AspNetCore.Mvc;
using HumpyApp.Models;
using HumpyApp.Services;
using System;
using System.Linq;

namespace HumpyApp.Controllers
{
    [Route("api/history")]
    [ApiController]
    public class HistoryController : ControllerBase
    {
        private readonly HistoryService _historyService;

        public HistoryController(HistoryService historyService)
        {
            _historyService = historyService;
        }

        [HttpGet("{id_user}")]
        public IActionResult GetHistory(int id_user)
        {
            var history = _historyService.GetHistoryByUserId(id_user);
            if (history == null || !history.Any())
                return NotFound("No history found");
            return Ok(history);
        }

        [HttpPost]
        public IActionResult AddHistory([FromBody] History history)
        {
            try
            {
                var added = _historyService.AddHistory(history);
                return CreatedAtAction(nameof(GetHistory), new { id_user = added.id_user }, added);
            }
            catch (ArgumentException ex)
            {
                return BadRequest(ex.Message);
            }
        }

        [HttpGet("with-music/{id_user}")]
        public IActionResult GetHistoryWithMusic(int id_user)
        {
            var history = _historyService.GetHistoryWithMusicByUserId(id_user);
            if (history == null || !history.Any())
                return NotFound("No history found");
            return Ok(history);
        }
    }
}
