using System.Net;
using System.Net.Http.Headers;
using System.Text.Json;
using SharedLibraryCore;
using SharedLibraryCore.Interfaces;

namespace BotWarfareMonitor;

public sealed class Plugin : IPlugin
{
    public string Name => "Bot Warfare Monitor";
    public float Version => 0.1f;
    public string Author => "Bot Warfare contributors";

    private CancellationTokenSource? _stop;
    private Task? _worker;
    private HttpClient? _http;

    private sealed record Registration(string Name, int Port, string TokenFile);

    public Task OnLoadAsync(IManager manager)
    {
        string? path = Environment.GetEnvironmentVariable("BW_MONITOR_CONFIG");
        if (string.IsNullOrWhiteSpace(path))
            return Task.CompletedTask;
        try
        {
            if (new FileInfo(path).Length > 65536)
                throw new InvalidDataException();
            var registrations = JsonSerializer.Deserialize<Registration[]>(File.ReadAllText(path), new JsonSerializerOptions { PropertyNameCaseInsensitive = true }) ?? [];
            if (registrations.Length is < 1 or > 16 || registrations.Any(r => string.IsNullOrWhiteSpace(r.Name) || r.Name.Length > 64 || !r.Name.All(c => char.IsAsciiLetterOrDigit(c) || c is '-' or '_') || r.Port is < 1024 or > 65535 || !Path.IsPathFullyQualified(r.TokenFile)) || registrations.Select(r => r.Name).Distinct().Count() != registrations.Length || registrations.Select(r => r.Port).Distinct().Count() != registrations.Length)
                throw new InvalidDataException();
            _http = new HttpClient(new HttpClientHandler { UseProxy = false, AllowAutoRedirect = false }) { Timeout = TimeSpan.FromSeconds(5) };
            _stop = new CancellationTokenSource();
            _worker = Task.Run(() => PollAsync(registrations, _http, _stop.Token));
        }
        catch (Exception)
        {
            Console.WriteLine("[Bot Warfare] Monitor disabled: invalid configuration.");
        }
        return Task.CompletedTask;
    }

    public Task OnEventAsync(GameEvent gameEvent, Server server) => Task.CompletedTask;
    public Task OnTickAsync(Server server) => Task.CompletedTask;

    private static async Task PollAsync(Registration[] registrations, HttpClient http, CancellationToken cancellation)
    {
        var previous = new Dictionary<string, string>();
        while (!cancellation.IsCancellationRequested)
        {
            foreach (var registration in registrations)
            {
                cancellation.ThrowIfCancellationRequested();
                string current = "unavailable";
                try
                {
                    var info = new FileInfo(registration.TokenFile);
                    if (info.Length > 256 || info.LinkTarget != null)
                        throw new InvalidDataException();
                    if (!OperatingSystem.IsWindows() && (File.GetUnixFileMode(registration.TokenFile) & (UnixFileMode.GroupRead | UnixFileMode.GroupWrite | UnixFileMode.GroupExecute | UnixFileMode.OtherRead | UnixFileMode.OtherWrite | UnixFileMode.OtherExecute)) != 0)
                        throw new InvalidDataException();
                    var token = (await File.ReadAllTextAsync(registration.TokenFile, cancellation)).Trim();
                    if (token.Length != 43 || !token.All(c => char.IsAsciiLetterOrDigit(c) || c is '-' or '_'))
                        throw new InvalidDataException();
                    using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
                    deadline.CancelAfter(TimeSpan.FromSeconds(5));
                    using var request = new HttpRequestMessage(HttpMethod.Get, $"http://127.0.0.1:{registration.Port}/api/v1/monitor");
                    request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", token);
                    using var response = await http.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, deadline.Token);
                    if (response.StatusCode != HttpStatusCode.OK)
                        throw new InvalidDataException();
                    await using var stream = await response.Content.ReadAsStreamAsync(deadline.Token);
                    using var buffer = new MemoryStream();
                    byte[] chunk = new byte[8192];
                    int bytes;
                    while ((bytes = await stream.ReadAsync(chunk, deadline.Token)) != 0)
                    {
                        if (buffer.Length + bytes > 1024 * 1024)
                            throw new InvalidDataException();
                        buffer.Write(chunk, 0, bytes);
                    }
                    using var document = JsonDocument.Parse(buffer.ToArray());
                    var root = document.RootElement;
                    if (root.GetProperty("format").GetInt32() != 1)
                        throw new InvalidDataException();
                    var policy = root.GetProperty("observed_policy");
                    string id = policy.ValueKind == JsonValueKind.Object ? policy.GetProperty("id").GetString() ?? "unknown" : "none";
                    if (id.Length > 64 || !id.All(c => char.IsAsciiLetterOrDigit(c) || c is '-' or '_'))
                        throw new InvalidDataException();
                    current = $"runtime={root.GetProperty("runtime_present").GetBoolean()}, policy={id}";
                }
                catch (OperationCanceledException) when (cancellation.IsCancellationRequested)
                {
                    return;
                }
                catch (Exception)
                {
                    // Never emit token, path or response content.
                }
                if (!previous.TryGetValue(registration.Name, out var old) || old != current)
                {
                    Console.WriteLine($"[Bot Warfare] {registration.Name}: {current}");
                    previous[registration.Name] = current;
                }
            }
            await Task.Delay(TimeSpan.FromSeconds(60), cancellation);
        }
    }

    public async Task OnUnloadAsync()
    {
        if (_stop is null)
            return;
        _stop.Cancel();
        try
        {
            if (_worker != null)
                await _worker;
        }
        catch (OperationCanceledException) { }
        finally
        {
            _http?.Dispose();
            _stop.Dispose();
        }
    }
}
