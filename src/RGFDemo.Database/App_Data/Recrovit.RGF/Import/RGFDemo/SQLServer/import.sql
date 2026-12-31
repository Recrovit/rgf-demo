RgfCmd.InitialCreate.ExecuteSQLFile Northwind.sql
GO

RgfCmd.IfVersion(RGFDemo:null).Import RGFDemo/rgf_menu.json
GO

RgfCmd.IfVersion(RGFDemo:null).ExecuteSQLFile 1.0/import-1.0.sql
GO

RgfCmd.IfVersion(RGFDemo:1.0).ExecuteSQLFile 1.1/import-1.1.sql
GO

RgfCmd.IfVersion(RGFDemo.Recroby:null).InitialCreate.SetVersion(RGFDemo.Recroby:pending)
GO

RgfCmd.IfVersion(RGFDemo.Recroby:pending).ExecuteSQLFile init-recroby.sql
GO

RgfCmd.IfVersion(RGFDemo.Recroby:pending).SetVersion(RGFDemo.Recroby:1.0)
GO
