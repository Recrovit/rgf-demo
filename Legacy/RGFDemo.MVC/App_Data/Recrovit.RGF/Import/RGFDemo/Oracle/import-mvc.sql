RgfCmd.InitialCreate.ExecuteSQLFile RGFDemo/Oracle/northwind.sql
/

--RgfCmd.IfVersion(RGFDemo:null).ExecuteSQLFile skip-entity-import/import.sql
-- Uncomment the line above only for the legacy RGF.Test suite, which creates its own entities.
/

RgfCmd.IfVersion(RGFDemo:null).Import RGFDemo/rgf_menu.json
/

RgfCmd.IfVersion(RGFDemo:null).ExecuteSQLFile RGFDemo/Oracle/1.0/import-1.0.sql
/

RgfCmd.IfVersion(RGFDemo:1.0).ExecuteSQLFile RGFDemo/Oracle/1.1/import-1.1.sql
/
