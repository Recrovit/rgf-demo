RgfCmd.InitialCreate.ExecuteSQLFile RGFDemo/SQLServer/Northwind.sql
GO

--RgfCmd.IfVersion(RGFDemo:null).ExecuteSQLFile skip-entity-import/import.sql
-- Uncomment the line above only for the legacy RGF.Test suite, which creates its own entities.
GO

RgfCmd.IfVersion(RGFDemo:null).Import RGFDemo/rgf_menu.json
GO

RgfCmd.IfVersion(RGFDemo:null).ExecuteSQLFile RGFDemo/SQLServer/1.0/import-1.0.sql
GO

RgfCmd.IfVersion(RGFDemo:1.0).ExecuteSQLFile RGFDemo/SQLServer/1.1/import-1.1.sql
GO
