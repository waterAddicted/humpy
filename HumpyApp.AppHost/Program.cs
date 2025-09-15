var builder = DistributedApplication.CreateBuilder(args);

builder.AddProject<Projects.HumpyApp>("humpyapp");

builder.Build().Run();
