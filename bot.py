import discord
from discord.ext import commands
import aiohttp
from aiohttp import web
import asyncio

# ===== CONFIGURAÇÃO =====
DISCORD_BOT_TOKEN = "MTQ2ODAyOTk4NzQxOTMyODU0NA.Gswbzt.TLTkykFgJFYEMfDaavoqRlv-tVvlmAuNcMByFs"  # NUNCA exponha em código público!
INTENTS = discord.Intents.default()
INTENTS.members = True
# ========================

bot = commands.Bot(command_prefix="!", intents=INTENTS)

class WebhookCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.app = web.Application()
        self.app.router.add_post('/notify', self.notify)
        self.runner = None

    async def notify(self, request):
        data = await request.json()
        discord_user = data.get("discord_user")
        skins = data.get("found_skins", [])
        if not discord_user or not skins:
            return web.json_response({"error": "Faltando dados"}, status=400)
        
        # AGORA o loop está rodando, create_task funciona
        asyncio.create_task(self.send_dm(discord_user, skins))
        return web.json_response({"status": "ok"})

    async def send_dm(self, discord_user, skins):
        user = None
        if discord_user.isdigit():
            user = self.bot.get_user(int(discord_user))
        if not user:
            for member in self.bot.get_all_members():
                if str(member) == discord_user:
                    user = member
                    break
        if not user:
            print(f"Usuário {discord_user} não encontrado.")
            return
        try:
            skins_str = "\n".join(f"- {s}" for s in skins)
            msg = f"🔥 Suas skins desejadas apareceram na loja!\n{skins_str}"
            await user.send(msg)
            print(f"DM enviada para {discord_user}")
        except Exception as e:
            print(f"Erro ao enviar DM: {e}")

    async def cog_load(self):
        self.runner = web.AppRunner(self.app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, '0.0.0.0', 5000)
        await site.start()
        print("Servidor web iniciado na porta 5000")

    async def cog_unload(self):
        if self.runner:
            await self.runner.cleanup()

async def main():
    async with bot:
        await bot.add_cog(WebhookCog(bot))
        await bot.start(DISCORD_BOT_TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
