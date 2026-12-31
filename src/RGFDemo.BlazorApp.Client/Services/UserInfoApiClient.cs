using System.Net;
using System.Net.Http.Json;
using RGFDemo.BlazorApp.Client.Models;
using Recrovit.RecroGridFramework.Client.Blazor.Services;

namespace RGFDemo.BlazorApp.Client.Services;

public sealed class UserInfoApiClient(IHostApiInvoker hostApi) : IUserInfoApiClient
{
    public async Task<UserInfoDto> GetAsync(CancellationToken cancellationToken = default)
    {
        using var response = await hostApi.GetAsync("/api/userinfo", cancellationToken);

        if (response.StatusCode is HttpStatusCode.Unauthorized or HttpStatusCode.Forbidden)
        {
            throw new InvalidOperationException($"No permission to access the endpoint. {response.StatusCode}");
        }

        response.EnsureSuccessStatusCode();

        var payload = await response.Content.ReadFromJsonAsync<UserInfoDto>(cancellationToken: cancellationToken);
        return payload ?? throw new InvalidOperationException("The endpoint returned an empty payload.");
    }
}
