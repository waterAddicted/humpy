using Microsoft.AspNetCore.Mvc;
using HumpyApp.Models;
using HumpyApp.Services;
using System.Collections.Generic;
using System.Threading.Tasks;

namespace HumpyApp.Controllers
{
    [Route("api/customers")]
    [ApiController]
    public class CustomerController : ControllerBase
    {
        private readonly CustomerService _customerService;

        public CustomerController(CustomerService customerService)
        {
            _customerService = customerService;
        }

        [HttpGet]
        public ActionResult<IEnumerable<Customer>> GetCustomers()
        {
            return _customerService.GetCustomers();
        }

        [HttpGet("{id}")]
        public async Task<IActionResult> GetCustomerById(int id)
        {
            var customer = await _customerService.GetCustomerById(id);
            if (customer == null)
            {
                return NotFound();
            }
            return Ok(customer);
        }

        [HttpPost]
        public async Task<IActionResult> AddCustomer([FromBody] Customer customer)
        {
            if (customer == null)
            {
                return BadRequest("Invalid customer data.");
            }
            if (!ModelState.IsValid)
            {
                return BadRequest(ModelState);
            }
            if (customer.user_age < 0 || customer.user_age > 120)
            {
                return BadRequest("user_age must be between 0 and 120.");
            }
            var added = await _customerService.AddCustomer(customer);
            return CreatedAtAction(nameof(GetCustomerById), new { id = added.id_user }, added);
        }
    }
}
