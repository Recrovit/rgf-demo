using Microsoft.AspNetCore.Components.WebAssembly.Hosting;
using Recrovit.RecroGridFramework.Client.Blazor;
using Recrovit.RecroGridFramework.Client.Blazor.SessionAuth;
using Recrovit.RecroGridFramework.Client.Blazor.UI;
using RGFDemo.BlazorApp.Client.Components;
using RGFDemo.BlazorApp.Client.Layout;
using RGFDemo.BlazorApp.Client.Services;
using ScDemo.Northwind;

var builder = WebAssemblyHostBuilder.CreateDefault(args);

builder.Logging.AddConfiguration(builder.Configuration.GetSection("Logging"));

builder.Services.AddRgfBlazorSessionAuthClientServices(builder.Configuration, builder.HostEnvironment.BaseAddress);
builder.Services.AddScoped<IUserInfoApiClient, UserInfoApiClient>();

builder.Services.AddRecrovitComponentRouting(typeof(RgfLayout), options =>
{
    options.AddRouteAssembly(typeof(Program).Assembly);
});

var host = builder.Build();

await host.Services.InitializeRgfBlazorAsync();
await host.Services.InitializeRgfUIAsync();

RgfBlazorConfiguration.RegisterEntityComponent<ProductComponent>(NorthwindEntityKeys.Product);
RgfBlazorConfiguration.RegisterEntityComponent<OrderDetailsComponent>(NorthwindEntityKeys.OrderDetail);

await host.RunAsync();
