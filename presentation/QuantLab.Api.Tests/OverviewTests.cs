using System.Net;
using System.Text.Json.Nodes;

namespace QuantLab.Api.Tests;

public class OverviewTests
{
    [Fact]
    public async Task DistinguishesEmptyMissingStaleIncompatibleAndUnreadable()
    {
        var directory = Directory.CreateTempSubdirectory();
        try
        {
            using var api = Fixture.Api(directory.FullName);
            using var client = api.CreateClient();
            var token = TestContext.Current.CancellationToken;
            const string url = "/api/overview";
            var empty = JsonNode.Parse(await client.GetStringAsync(url, token));
            Assert.Empty(empty!["items"]!.AsArray());
            File.Copy(Fixture.File("hypotheses.parquet"), Path.Combine(directory.FullName, "hypotheses.parquet"));
            Assert.Equal(HttpStatusCode.NotFound, (await client.GetAsync(url, token)).StatusCode);

            var path = Path.Combine(directory.FullName, "overview.json");
            var snapshot = JsonNode.Parse(await File.ReadAllTextAsync(Fixture.File("overview.json"), token))!;
            snapshot["registryHash"] = "old";
            await File.WriteAllTextAsync(path, snapshot.ToJsonString(), token);
            Assert.Equal(HttpStatusCode.Conflict, (await client.GetAsync(url, token)).StatusCode);
            snapshot["schemaVersion"] = 99;
            await File.WriteAllTextAsync(path, snapshot.ToJsonString(), token);
            Assert.Contains("Incompatible", await (await client.GetAsync(url, token)).Content.ReadAsStringAsync(token));
            await File.WriteAllTextAsync(path, "{", token);
            Assert.Equal(HttpStatusCode.ServiceUnavailable, (await client.GetAsync(url, token)).StatusCode);
        }
        finally
        {
            directory.Delete(true);
        }
    }
}
