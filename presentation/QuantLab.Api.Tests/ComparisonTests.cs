using System.Net;
using System.Text.Json.Nodes;

namespace QuantLab.Api.Tests;

public class ComparisonTests
{
    [Theory]
    [InlineData("demo_pairs", 400)]
    [InlineData("demo_pairs,demo_pairs", 400)]
    [InlineData("demo_pairs,unknown", 404)]
    [InlineData("demo_pairs,demo_momentum", 200)]
    [InlineData("demo_pairs,demo_momentum,demo_select,demo_xsmom,demo_reversal", 200)]
    [InlineData("demo_pairs,demo_momentum,demo_select,demo_xsmom,demo_reversal,demo_portfolio", 400)]
    public async Task ValidatesAndPreservesOrder(string ids, int status)
    {
        using var api = Fixture.Api(Fixture.Store);
        var token = TestContext.Current.CancellationToken;
        using var response = await api.CreateClient().GetAsync("/api/comparison?ids=" + ids, token);
        Assert.Equal((HttpStatusCode)status, response.StatusCode);
        if (!response.IsSuccessStatusCode) return;

        var rows = JsonNode.Parse(await response.Content.ReadAsStringAsync(token))!.AsArray();
        Assert.Equal(ids.Split(','), rows.Select(r => r!["id"]!.GetValue<string>()));
        Assert.Null(rows[0]!["holdout"]);
        Assert.NotNull(rows[1]!["holdout"]);
        Assert.Equal(2, rows[1]!["training"]!["benchmarks"]!.AsArray().Count);
        Assert.NotNull(rows[1]!["holdout"]!["benchmarks"]![0]!["trackingError"]);
        Assert.Null(rows[1]!["holdout"]!["pairs"]!["demo_pairs"]);
        if (rows.Count == 2)
            Assert.NotEmpty(rows[0]!["series"]!.AsArray());
        else
            Assert.All(rows, r => Assert.Null(r!["series"]));
    }
}
