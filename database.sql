CREATE DATABASE humpy
go
use humpy

go


CREATE TABLE [dbo].[Customer](
	[id_user] [int] IDENTITY(1,1) NOT NULL,
	[user_email] [varchar](255) NOT NULL,
	[user_age] [int] NULL,
	[user_password] [varchar](255) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id_user] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Object:  Table [dbo].[History]    Script Date: 8/29/2025 2:38:58 AM ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[History](
	[id_history] [int] IDENTITY(1,1) NOT NULL,
	[id_user] [int] NOT NULL,
	[id_music] [int] NOT NULL,
	[history_date] [date] NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id_history] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
/****** Object:  Table [dbo].[Music]    Script Date: 8/29/2025 2:38:58 AM ******/
SET ANSI_NULLS ON
GO
SET QUOTED_IDENTIFIER ON
GO
CREATE TABLE [dbo].[Music](
	[id_music] [int] IDENTITY(1,1) NOT NULL,
	[music_name] [varchar](255) NOT NULL,
	[music_artist] [varchar](255) NOT NULL,
	[music_duration] [float] NULL,
	[music_img_url] [varchar](100) NOT NULL,
PRIMARY KEY CLUSTERED 
(
	[id_music] ASC
)WITH (PAD_INDEX = OFF, STATISTICS_NORECOMPUTE = OFF, IGNORE_DUP_KEY = OFF, ALLOW_ROW_LOCKS = ON, ALLOW_PAGE_LOCKS = ON, OPTIMIZE_FOR_SEQUENTIAL_KEY = OFF) ON [PRIMARY]
) ON [PRIMARY]
GO
ALTER TABLE [dbo].[History] ADD  DEFAULT (getdate()) FOR [history_date]
GO
ALTER TABLE [dbo].[History]  WITH CHECK ADD  CONSTRAINT [FK_History_Customer] FOREIGN KEY([id_user])
REFERENCES [dbo].[Customer] ([id_user])
GO
ALTER TABLE [dbo].[History] CHECK CONSTRAINT [FK_History_Customer]
GO
ALTER TABLE [dbo].[History]  WITH CHECK ADD  CONSTRAINT [FK_History_Music] FOREIGN KEY([id_music])
REFERENCES [dbo].[Music] ([id_music])
GO
ALTER TABLE [dbo].[History] CHECK CONSTRAINT [FK_History_Music]
GO
