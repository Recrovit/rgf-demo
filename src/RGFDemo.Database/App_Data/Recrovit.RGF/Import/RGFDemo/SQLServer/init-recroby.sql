-- This script creates a local admin profile and grants it model access and AI credits
-- for testing Recroby in the demo. Production applications do not need this script.

SET XACT_ABORT ON;
BEGIN TRY
    BEGIN TRANSACTION;
    DECLARE @usr nvarchar(450) = NEWID(), @role nvarchar(450) = NEWID(), @account int;
    DECLARE @state nvarchar(100);
    SELECT @state = ConfigValue FROM RecroGrid.RecroGrid_Framework WITH (UPDLOCK, HOLDLOCK)
        WHERE ConfigName = 'RGFDemo.Recroby';
    IF NOT (
        ISNULL(@state, '') = 'pending'
        AND (SELECT COUNT(*) FROM RGF_IdentityRole WHERE RoleName = 'RGF.Administrators') = 1
        AND (SELECT COUNT(*) FROM RGF_IdentityRole WHERE RoleName = 'Users') = 1
    )
        THROW 51000, 'Unexpected demo import state or missing RGF roles.', 1;

    IF NOT EXISTS (SELECT 1 FROM RGF_IdentityUser)
        AND NOT EXISTS (SELECT 1 FROM RGF_AiModel)
        AND NOT EXISTS (SELECT 1 FROM RGF_AiCreditAccount)
        AND NOT EXISTS (SELECT 1 FROM RGF_IdentityRole WHERE RoleName = 'RGFDemo.Recroby')
    BEGIN
        INSERT INTO RGF_IdentityUser (UserId, UserName, Issuer, ObjectId, Language, CreditMode, RowVersion)
            VALUES (@usr, 'RGF admin', 'https://localhost:11900', 'b627b498-2cae-41c1-8c3d-028d709f0f15', 'eng', 1, 0);
        INSERT INTO RGF_IdentityRole (RoleId, RoleName, Source)
            VALUES (@role, 'RGFDemo.Recroby', 'RGFDemo');
        INSERT INTO RGF_IdentityUserRole (UserId, RoleId)
            SELECT @usr, RoleId FROM RGF_IdentityRole WHERE RoleName IN ('RGF.Administrators', 'Users', 'RGFDemo.Recroby');

        INSERT INTO RGF_AiCreditAccount (AccountKey, CreditMode, AccountingTarget, AccountingBackend, Balance, RowVersion)
            VALUES ('RGFDemo', 3, 0, 0, 10, 0);
        SET @account = SCOPE_IDENTITY();
        INSERT INTO RGF_AiModel (Provider, Model, AccountingTarget, AiCreditAccountId,
            InputPricePerMillion, CachedInputPricePerMillion, OutputPricePerMillion, RowVersion)
            SELECT 'OpenAI', 'Luna', 0, @account, 1, 0.1, 5, 0
            UNION ALL
            SELECT 'OpenAI', 'Terra', 0, @account, 1, 0.1, 5, 0;
        INSERT INTO RGF_AiModelRole (AiModelId, RoleId)
            SELECT AiModelId, @role FROM RGF_AiModel WHERE AiCreditAccountId = @account;
    END;

    -- SetVersion commits separately. On retry, accept only a complete seed transaction.
    IF NOT (
        (SELECT COUNT(*) FROM RGF_IdentityUser) = 1
        AND (SELECT COUNT(*) FROM RGF_IdentityUserRole) = 3
        AND (SELECT COUNT(DISTINCT r.RoleName) FROM RGF_IdentityUser u
             JOIN RGF_IdentityUserRole ur ON ur.UserId = u.UserId
             JOIN RGF_IdentityRole r ON r.RoleId = ur.RoleId
             WHERE u.Issuer = 'https://localhost:11900' AND u.ObjectId = 'b627b498-2cae-41c1-8c3d-028d709f0f15'
               AND u.UserName = 'RGF admin' AND u.Language = 'eng' AND u.CreditMode = 1
               AND r.RoleName IN ('RGF.Administrators', 'Users', 'RGFDemo.Recroby')) = 3
        AND (SELECT COUNT(*) FROM RGF_AiCreditAccount) = 1
        AND (SELECT COUNT(*) FROM RGF_AiModel) = 2
        AND (SELECT COUNT(*) FROM RGF_AiModelRole) = 2
        AND (SELECT COUNT(DISTINCT m.Model) FROM RGF_AiModel m
             JOIN RGF_AiCreditAccount a ON a.AiCreditAccountId = m.AiCreditAccountId
             JOIN RGF_AiModelRole mr ON mr.AiModelId = m.AiModelId
             JOIN RGF_IdentityRole r ON r.RoleId = mr.RoleId
             WHERE r.RoleName = 'RGFDemo.Recroby' AND r.Source = 'RGFDemo'
               AND a.AccountKey = 'RGFDemo' AND a.CreditMode = 3 AND a.Balance = 10
               AND a.AccountingTarget = 0 AND a.AccountingBackend = 0
               AND m.Provider = 'OpenAI' AND m.Model IN ('Luna', 'Terra') AND m.AccountingTarget = 0
               AND m.InputPricePerMillion = 1 AND m.CachedInputPricePerMillion = 0.1 AND m.OutputPricePerMillion = 5) = 2
    )
        THROW 51000, 'Conflicting or incomplete Recroby demo data. Check roles, models and credits.', 1;
    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;
GO
