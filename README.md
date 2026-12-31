# RecroGrid Framework Demo

RecroGrid Framework (RGF) is a .NET framework for building business applications with ASP.NET Core, Entity Framework Core and Blazor. The Northwind demo shows how the same data supports order entry and sales analysis. A discount entered on an order line affects the net revenue that the sales dashboards group by month, product category and customer country.

The server defines fields, relationships and editing options in entity metadata. RGF uses those definitions to build grids, forms and navigation between related records. The demo adds application-specific behavior through Blazor field templates, shared validation rules and server-side commands.

## Exploring Northwind

### From a customer to an order line

The customer, order and order detail entities form a master-detail workflow. A user can find a customer, open that customer's orders and inspect the products, quantities and discounts on an individual order. The relationships in the Northwind metadata tell RGF which records belong in each detail grid.

The Blazor Workspace supports Grid, Tree and Chart views. Users can combine filter conditions, sort records and chart aggregated values. Signed-in users with a valid profile can save a named Grid view and share its URL. The recipient's permissions still determine which data is visible.

### Sales analysis and dashboards

The sample includes two dashboards built from saved views of Northwind order details. Both use the same sales figures to answer different questions.

| Dashboard | Business question | Views |
| --- | --- | --- |
| **1997 Sales Overview** | How did sales change over the year? | Monthly net revenue, gross revenue, discounts, units sold and the top employees by net revenue |
| **1997 Sales Breakdown** | Which products and customers contributed the most revenue? | Net revenue by product category and customer country, top products and customer companies |

The Breakdown dashboard ranks products twice, once by net revenue and once by the number of order lines on which they appear. Comparing the two lists shows whether the products ordered most often also generate the most revenue.

### Natural language filters with Recroby

Recroby is the RGF assistant for exploring the data model and working with filters. With an AI provider configured and access to a model, a user can ask which grid contains product prices, then refine the active Products grid in conversation.

> Show only Chai and Chang.
>
> Replace Chang with Aniseed Syrup.

Recroby checks each request against the grid's available fields, filter operators and user permissions. The resulting filter matches Chai and Aniseed Syrup. The product records remain unchanged. Saving the revised view is a separate action.

## Extending the application

The order detail form illustrates how much code a customization requires. A field template changes the discount editor while RGF continues to render the rest of the form.

| Requirement | Framework support | Northwind implementation |
| --- | --- | --- |
| Edit a discount | Blazor field templates | `OrderDetailsComponent` adds a slider and tooltip alongside the standard discount input. |
| Enforce a business rule | Validation events and localized messages | `OrderDetailValidation` accepts zero or a value from 0.01 through 0.90. RecroDict supplies the field error message. |
| Inspect access rights | Custom menu commands and RecroSec permission checks | `RgProduct` adds commands that report the current user's permissions for a product and check a custom permission. |

The discount rule lives in `RGFDemo.Shared`. The client calls it from `OrderDetailsComponent.razor.cs` to give immediate feedback, and the Web API enforces it in `RgOrderDetail.OnValidationAsync`. Changing the accepted range requires editing a single rule.

## Application architecture

1. **Blazor host and client.** `RGFDemo.BlazorApp` signs users in through OpenID Connect with `RGF.Demo.IDP`. The browser uses a session cookie. The host manages tokens and forwards API requests from `RGFDemo.BlazorApp.Client` with a bearer token.
2. **Web API.** At startup, `RGFDemo.WebAPI` calls `AddRGFWithRecroby` to register RGF Core and Recroby. The API validates incoming bearer tokens, and RecroSec controls access to data and operations. Administrators can manage users and roles through the Identity pages.
3. **Data and metadata.** `RGFDemo.Models` contains the generated Northwind entities. `RGFDemo.Database` references RGF Core directly and supplies the database context, import scripts, entity definitions, translations and dashboard layouts. RecroDict resolves labels and messages for the selected language.

## Documentation

- [RecroGrid Framework](https://recrogridframework.com/) — product overview and features.
- [Documentation](https://recrovit.github.io/recrogrid-framework-docs/) — getting started, configuration and integration guides.
- [API Reference](https://recrovit.github.io/recrogrid-framework-docs/api-reference/latest/api/) — public .NET types and members.

The guides on [creating the backend API](https://recrovit.github.io/recrogrid-framework-docs/en/latest/docs/get-started/server-side/create-backend-api.html), [backend authentication](https://recrovit.github.io/recrogrid-framework-docs/en/latest/docs/configuration/authentication/backend-api-authentication.html) and [proxy-based API access](https://recrovit.github.io/recrogrid-framework-docs/en/latest/docs/configuration/api/proxy-based-access.html) cover the architecture used in this demo.

## Run the Blazor demo locally

The local demo requires Windows, Visual Studio with .NET 10 web development support and IIS Express, the .NET 10 SDK, trusted local HTTPS certificates and the default SQL Server LocalDB instance (`MSSQLLocalDB`). Ports 11900, 11913 and 44316 must be available.

The entry point for a fresh clone is `rgf-demo.slnx` in Visual Studio with **Debug** or **Release** selected. Both build configurations use the same local launch profiles. The profiles in each project's `Properties/launchSettings.json` set the runtime environment to `Development` and supply the local HTTPS addresses. The default LocalDB setup requires no configuration changes.

In Solution Explorer, **Debug → Start New Instance** on a project's context menu starts it with the selected profile. The three projects start separately in the order below. Each service must finish initializing before the next one starts and remain running throughout the session.

| Order | Project | Launch profile | HTTPS address |
| --- | --- | --- | --- |
| 1 | `RGF.Demo.IDP` | `SelfHost` | https://localhost:11900 |
| 2 | `RGFDemo.WebAPI` | `https` | https://localhost:11913 |
| 3 | `RGFDemo.BlazorApp` | `IIS Express` | https://localhost:44316 |

On a fresh installation, the identity provider creates the demo accounts. The Web API initializes the database and imports Northwind and the Recroby settings. This first startup takes longer than subsequent launches. The Blazor host opens the browser and serves `RGFDemo.BlazorApp.Client` automatically.

**Enter Demo App** opens the sign-in page. The administrator credentials are `admin` and `rgfdemo`. After sign-in, **Northwind → Products** opens the product grid, **1997 Sales Overview Dashboard** shows sales figures and **User Information** shows the signed-in profile.

The local accounts `user1`, `user2` and `user3` share the same demo password and have limited permissions. These accounts and databases are intended for local development only.

### Optional Recroby setup

The Web API ships with the placeholder `<YOUR_OPENAI_API_KEY>` in `appsettings.json`. The demo starts and Recroby stays visible with this placeholder. An administrator who sends a message with the placeholder receives a provider configuration error.

Each tester supplies a personal OpenAI key with access to the selected model. The Web API reads `Recrovit:AI:Providers:OpenAI:ApiKey` from the `Duende` user secrets store in Development. Alternatively, the environment variable `Recrovit__AI__Providers__OpenAI__ApiKey` can be set before Visual Studio starts. Restarting the Web API applies the change. The key belongs only on the server and must stay out of source control.

On a fresh demo database, the Web API import grants only the local Duende `admin` account access to the `Luna` and `Terra` models through the `RGFDemo.Recroby` role. Both models share a prepaid balance of 10 AI credits. Existing databases without Recroby settings require manual setup.

Older IDP databases may have a different administrator subject. In that case, the issuer and subject mapping needs verification before model access is granted. A user needs both an enabled credit mode and a role with model access.

### Source dependencies

In Debug, the demo projects check for local projects in adjacent `rgf-core`, `rgf-client` and `rgf-recroby` checkouts. Each missing project reference falls back to the corresponding NuGet package. Release uses the NuGet package references.

The `rgf-demo.slnx` solution contains only projects from this repository. With only `rgf-demo` cloned, `dotnet build rgf-demo.slnx --configuration Debug -m:1` builds the entire solution using NuGet packages.

RGF Core and Recroby can also use sibling `rgf-legacy` and `recrovit-ai` projects, respectively. A development branch may require a local NuGet feed if the referenced package versions have not yet been published.

### Database and address settings

The IDP uses `ConnectionStrings:DefaultConnection` for `RGF.Demo.IDP`. The Web API uses `ConnectionStrings:SQLServer` for `RGFDemo`. Each setting belongs in the corresponding project's configuration. Changes to the host address also require matching redirect URIs in the IDP client registration, the host proxy address and the API's allowed origins.

### Local database imports

The Web API and MVC each have a `Custom.sql` entry point for SQL Server, PostgreSQL and Oracle. The Web API runs `RGFDemo/<provider>/import.sql` at startup. MVC runs `RGFDemo/<provider>/import-mvc.sql` during manual initialization on a separate database. Both use the shared Northwind data, entity metadata, translations and dashboards from `RGFDemo.Database`.

Only the Web API import calls `init-recroby.sql` after the Northwind import. The `RGFDemo.Recroby` version marker changes from `pending` to `1.0` when initialization completes. An interrupted initialization can resume on the next startup. Subsequent startups preserve role assignments and the remaining credit balance.

The legacy `RGF.Test` suite creates its own entities. Before rebuilding MVC and initializing a fresh test database, the tester uncomments the `skip-entity-import/import.sql` line in the MVC project's `import-mvc.sql` for the selected provider. This loads the Northwind menu and sets `RGFDemo:skip-entity-import` to skip the versioned entity imports. The line stays commented for normal MVC use.

The Blazor host and Web API use the local Duende issuer `https://localhost:11900` by default. The IDP uses SQL Server for all three database choices. The RGF log records the import steps during initialization.

### Optional browser test

From the repository root, `python tests/debug_smoke.py` runs the browser test against prebuilt Debug binaries. The `--configuration Release` option selects prebuilt Release binaries. Both configurations run in `Development`. The test requires Python 3.11+, the Playwright Python package, Chrome and free demo ports. A running `MSSQLLocalDB` instance is required for the Blazor demo's IDP and for MVC with SQL Server.

The Blazor test starts the three applications separately on Kestrel and checks login, profile retrieval, both dashboards, order detail validation and Products. By default, `user1` signs in first. The `--admin-first` option starts with `admin`. A local simulator rejects the placeholder key on the first run. After a restart with a local test key, the test verifies that `admin` can use Recroby and that requests from `user1` never reach the provider. No OpenAI key is required.

The `--mvc` option runs only the manual initialization test against the selected build of `RGF.Demo.MVC`. The test expects the default `import-mvc.sql` path with entity imports enabled and checks that the Recroby initialization script is skipped.

Each run prints a unique ID and leaves the test databases in place.

| Database option | Test setup |
| --- | --- |
| `--database SQLServer` (default) | The runner creates a uniquely named database on LocalDB. |
| `--database PostgreSQL` | The runner replaces the explicit `Database` field in the `ConnectionStrings__PostgreSQL` environment variable with a unique test database name. |
| `--database Oracle26 --oracle-prepared` | The runner requires the Python `oracledb` package and a `ConnectionStrings__Oracle26` environment variable pointing to a dedicated Oracle 21c or later schema. The schema must be prepared manually and empty before each fresh run. |

## Other examples

The `Legacy` folder contains the standalone `RGFDemo.BlazorWasm` client and the `RGF.Demo.MVC` application. Both start separately. The MVC project profile shares port 11913 with the Web API, so only one of them can run on that port at a time.

MVC uses its own `RGFDemoMVC` database by default. For manual initialization, `Recrovit:RecroSec:SingleUserMode` must be `true` in the MVC configuration. The initialization page is available at `https://localhost:11913/RGF/Admin/InitDatabase`. After initialization, normal operation requires restoring the default value of `false` and restarting MVC.

## Related NuGet packages

The badges show published versions. The project files specify the versions used by the demo.

### Server

[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.AI.Recroby.svg?label=Recrovit.RecroGridFramework.AI.Recroby)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.AI.Recroby/)
[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.Core.svg?label=Recrovit.RecroGridFramework.Core)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.Core/)
[![NuGet Version](https://img.shields.io/nuget/v/RecroGrid.svg?label=RecroGrid)](https://www.nuget.org/packages/RecroGrid/)

### Blazor client and charts

[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.Abstraction.svg?label=Recrovit.RecroGridFramework.Abstraction)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.Abstraction/)
[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.Client.svg?label=Recrovit.RecroGridFramework.Client)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.Client/)
[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.Client.Blazor.svg?label=Recrovit.RecroGridFramework.Client.Blazor)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.Client.Blazor/)
[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.Client.Blazor.UI.svg?label=Recrovit.RecroGridFramework.Client.Blazor.UI)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.Client.Blazor.UI/)
[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.Blazor.RgfApexCharts.svg?label=Recrovit.RecroGridFramework.Blazor.RgfApexCharts)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.Blazor.RgfApexCharts/)

### Authentication and routing

[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.Client.Blazor.Host.OpenIdConnect.svg?label=Recrovit.RecroGridFramework.Client.Blazor.Host.OpenIdConnect)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.Client.Blazor.Host.OpenIdConnect/)
[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.RecroGridFramework.Client.Blazor.SessionAuth.svg?label=Recrovit.RecroGridFramework.Client.Blazor.SessionAuth)](https://www.nuget.org/packages/Recrovit.RecroGridFramework.Client.Blazor.SessionAuth/)
[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.AspNetCore.Authentication.OpenIdConnect?label=Recrovit.AspNetCore.Authentication.OpenIdConnect)](https://www.nuget.org/packages/Recrovit.AspNetCore.Authentication.OpenIdConnect/)
[![NuGet Version](https://img.shields.io/nuget/v/Recrovit.AspNetCore.Components.Routing.svg?label=Recrovit.AspNetCore.Components.Routing)](https://www.nuget.org/packages/Recrovit.AspNetCore.Components.Routing/)
