using HumpyApp.Models;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;

namespace HumpyApp.Services
{
    public class CustomerService
    {
        private readonly HumpyAppContext _context;

        public CustomerService(HumpyAppContext context)
        {
            _context = context;
        }

        public List<Customer> GetCustomers()
        {
            return _context.Customer.ToList();
        }

        public async Task<Customer> GetCustomerById(int id)
        {
            return await _context.Customer.FindAsync(id);
        }

        public async Task<Customer> AddCustomer(Customer customer)
        {
            if (customer == null)
                throw new System.ArgumentException("Invalid customer data.");
            _context.Customer.Add(customer);
            await _context.SaveChangesAsync();
            return customer;
        }
    }
} 