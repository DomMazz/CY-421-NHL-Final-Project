-- NHL Player Management API
-- CY-421 Cloud Computing - Final Project
-- Author: Dominick Mazzella
-- Fall 2026
--
-- Database: Azure SQL Database
-- Purpose: Reproduce the application's persistent database schema.
--
-- This script creates the Players table only if it does not exist.
-- It does not delete or overwrite existing player records.

IF OBJECT_ID(N'dbo.Players', N'U') IS NULL
BEGIN
    CREATE TABLE dbo.Players (
        id INT IDENTITY(1,1) PRIMARY KEY,

        name NVARCHAR(100) NOT NULL,
        team NVARCHAR(100) NOT NULL,
        position NVARCHAR(50) NOT NULL,

        jersey_number INT NOT NULL
            CHECK (jersey_number >= 0),

        goals INT NOT NULL
            CHECK (goals >= 0),

        assists INT NOT NULL
            CHECK (assists >= 0),

        is_elite_scorer BIT NOT NULL
            CONSTRAINT DF_Players_IsEliteScorer DEFAULT (0)
    );
END;
GO

-- Verify the database table structure.

SELECT
    COLUMN_NAME,
    DATA_TYPE,
    CHARACTER_MAXIMUM_LENGTH,
    IS_NULLABLE,
    COLUMN_DEFAULT
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_SCHEMA = 'dbo'
    AND TABLE_NAME = 'Players'
ORDER BY ORDINAL_POSITION;
GO