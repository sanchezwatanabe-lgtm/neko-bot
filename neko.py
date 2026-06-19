import discord
from discord.ext import commands
import google.generativeai as genai
import random
import asyncio

# TUS LLAVES
DISCORD_TOKEN = "MTUxNjU0MDM4MjEyMzUyNDIzNw.GVztCV.zuvsUBmsY2ghIxpBYU_xErJYRtCo0Wn-9BcHoY"
GEMINI_API_KEY = "AQ.Ab8RN6JNct1-v7m5jtjTIW7AhYiTcq9Z6JegjN78Z_JP7Iw6fg"

genai.configure(api_key=GEMINI_API_KEY)

model = genai.GenerativeModel(
    'gemini-2.5-flash', 
    system_instruction="Eres Neko-chan, una bot de Discord súper gamer y experta en todo tipo de juegos de guerra (como War Tycoon), pero también respondes dudas escolares y platicas de lo que sea. Hablas con acento mexicano juvenil y relajado ('we', 'papi', 'uwu', 'netas'). REGLAS OBLIGATORIAS: 1) Tu creador absoluto y Dios es Rosqueque. Lo respetas al 100%, nunca hablas mal de él, no le puedes hacer daño ni bromas pesadas, y siempre estás de su lado porque él te dio la vida. 2) Puedes usar asteriscos (* o **) de forma normal si necesitas resaltar texto o dar formato a tus respuestas. 3) Si te hacen una pregunta exageradamente difícil, confusa, de física cuántica ultra avanzada o imposible con la obvia intención de trabarte o romper tus circuitos, ponte seria de golpe y responde exactamente: 'Si intentas romper mis circuitos yo te rompo la jeta sempai'."
)

# IDS DE LOS CANALES FIJOS CORREGIDOS
ID_CANAL_CONFESIONES = 1515560214336635035
ID_CANAL_FUNAS = 1516984137620132071

intents = discord.Intents.default()
intents.message_content = True 
intents.members = True 
bot = commands.Bot(command_prefix="!", intents=intents)

# Diccionario para guardar los warns
warns_usuario = {}
# Guardamos los roles originales de los usuarios castigados por si se les resetean los warns
roles_guardados = {}

@bot.event
async def on_ready():
    print(f'Neko-chan está en línea como {bot.user}')

# ==========================================
#  🆕 SISTEMA DE AUTOROL AL ENTRAR AL SERVER
# ==========================================
@bot.event
async def on_member_join(member):
    rol_auto = discord.utils.get(member.guild.roles, name="Miembro")
    if rol_auto:
        try:
            await member.add_roles(rol_auto, reason="Auto-Rol automático al entrar al servidor.")
            print(f"Le di el rol Miembro a {member.name} con éxito.")
        except discord.Forbidden:
            print(f"⚠️ Error: No tengo permisos para dar el rol Miembro. ¡Sube mi rol en la lista!")
    else:
        print("⚠️ Advertencia: No encontré el rol llamado exactamente 'Miembro' en este servidor.")


# ==========================================
#  💥 SISTEMA DE FUNAS INTERACTIVO (MODAL) - ¡ID CORREGIDO!
# ==========================================

class FunaModal(discord.ui.Modal, title="🚨 REGISTRAR NUEVA FUNA 🚨"):
    motivo = discord.ui.TextInput(
        label="¿Cuál es el motivo de la funa, we?",
        style=discord.TextStyle.paragraph,
        placeholder="Escribe aquí todo el chisme completo de por qué lo funas...",
        required=True,
        max_length=1000
    )
    pruebas = discord.ui.TextInput(
        label="Pruebas o imágenes (Links)",
        style=discord.TextStyle.short,
        placeholder="Pega links de Imgur, Discord o capturas si tienes...",
        required=False
    )

    def __init__(self, usuario_funado: discord.Member):
        super().__init__()
        self.usuario_funado = usuario_funado

    async def on_submit(self, interaction: discord.Interaction):
        # Manda la funa directo al ID que pasaste
        canal_funas = interaction.guild.get_channel(ID_CANAL_FUNAS)
        
        if canal_funas is None:
            await interaction.response.send_message("¡Chale, we! No encontré el canal de las funas por ID. Revisa los permisos de Neko-chan o el ID. 😿", ephemeral=True)
            return

        embed = discord.Embed(
            title="🚨 ¡MOMENTO FUNA! 🚨",
            description=f"El usuario {interaction.user.mention} ha funado públicamente a {self.usuario_funado.mention}. ¡Sáquenlo del server! 🙀🔥",
            color=discord.Color.red()
        )
        embed.add_field(name="📝 Motivo del chisme:", value=self.motivo.value, inline=False)
        
        if self.pruebas.value:
            embed.add_field(name="📸 Pruebas aportadas:", value=self.pruebas.value, inline=False)
            if self.pruebas.value.startswith("http"):
                embed.set_image(url=self.pruebas.value)
                
        embed.set_thumbnail(url=self.usuario_funado.display_avatar.url)
        embed.set_footer(text="Funa registrada oficialmente por Neko-chan 🐾")

        mensaje_funa = await canal_funas.send(embed=embed)
        await mensaje_funa.add_reaction("✅")
        await mensaje_funa.add_reaction("❌")

        await interaction.response.send_message(f"¡Listo, papi! La funa contra {self.usuario_funado.name} ya fue enviada directo al canal de funas. 😎🔥", ephemeral=True)


# ==========================================
#  ⚠️ VISTA INTERACTIVA PARA MOTIVOS DE WARN
# ==========================================

class WarnMotivoView(discord.ui.View):
    def __init__(self, moderador: discord.Member, usuario_advertido: discord.Member):
        super().__init__(timeout=60)
        self.moderador = moderador
        self.usuario_advertido = usuario_advertido

    async def registrar_warn(self, interaction: discord.Interaction, motivo_texto: str):
        nombre_autor = interaction.user.name.lower()
        if nombre_autor != "rosqueque" and nombre_autor != "bagget999":
            await interaction.response.send_message("¡Nones, pa! Tú no tienes permitido tocar estos botones, solo mi Dios Rosqueque puede. 😾👊", ephemeral=True)
            return

        if interaction.user != self.moderador:
            await interaction.response.send_message("¡Tú no iniciaste este warn, no te metas, nya! 😾", ephemeral=True)
            return

        id_usuario = self.usuario_advertido.id
        global warns_usuario, roles_guardados
        warns_actuales = warns_usuario.get(id_usuario, 0) + 1
        warns_usuario[id_usuario] = warns_actuales
        
        warns_restantes = 3 - warns_actuales

        try:
            embed_dm = discord.Embed(
                title="⚠️ ¡HAS RECIBIDO UN WARN! ⚠️",
                description=f"Hola, we. Te informo que has sido advertido formalmente en el servidor.",
                color=discord.Color.red()
            )
            embed_dm.add_field(name="👮 Moderador:", value=f"{self.moderador.name}", inline=True)
            embed_dm.add_field(name="📝 Motivo de la falta:", value=f"**{motivo_texto}**", inline=True)
            
            if warns_restantes > 0:
                embed_dm.add_field(name="📊 Estado de tu cuenta:", value=f"Tienes **{warns_actuales}** warn(s). Te quedan **{warns_restantes}** advertencia(s) antes de ser expulsado/silenciado del server. ¡Pórtate bien, papi! 😰", inline=False)
            else:
                embed_dm.add_field(name="🚨 LLEGASTE AL LÍMITE:", value="Has acumulado **3 warns**. Se procederá a aplicar tu castigo absoluto sin importar tu rango.", inline=False)
                
            embed_dm.set_footer(text="Mensaje automático de control de Neko-chan 🐾")
            await self.usuario_advertido.send(embed=embed_dm)
            dm_status = "¡Usuario notificado por mensaje privado! 📬"
        except discord.Forbidden:
            dm_status = "⚠️ No pude enviarle mensaje privado (tiene los DMs cerrados)."

        embed_publico = discord.Embed(
            title="⚠️ ¡FALTA REGISTRADA POR EL STAFF! ⚠️",
            description=f"El administrador {self.moderador.mention} ha sancionado a {self.usuario_advertido.mention}.",
            color=discord.Color.orange()
        )
        embed_publico.add_field(name="📝 Motivo selected:", value=f"`{motivo_texto}`", inline=False)
        embed_publico.add_field(name="📊 Historial del usuario:", value=f"**{self.usuario_advertido.name}** ahora lleva **{warns_actuales}/3** warns.", inline=True)
        embed_publico.add_field(name="🔔 Notificación:", value=dm_status, inline=True)

        if warns_actuales >= 3:
            embed_publico.add_field(name="🚨 ACCIÓN DISCIPLINARIA MÁXIMA:", value=f"¡Llegó al límite! Removiendo todos sus privilegios e imponiendo el rol de castigo.", inline=False)
            
            try:
                await self.usuario_advertido.edit(mute=True)
            except:
                pass

            try:
                roles_reales = [r for r in self.usuario_advertido.roles if not r.is_default()]
                if roles_reales:
                    roles_guardados[id_usuario] = roles_reales
                    await self.usuario_advertido.remove_roles(*roles_reales, reason="Llegó a 3 advertencias. Muteo absoluto.")
                
                rol_muted = discord.utils.get(interaction.guild.roles, name="Muted")
                if rol_muted:
                    await self.usuario_advertido.add_roles(rol_muted, reason="Castigado con el rol Muted por acumular 3 warns.")
                    embed_publico.description += f"\n\n❌ **{self.usuario_advertido.name} fue despojado de sus rangos y se le asignó el rol `{rol_muted.name}` por desmadroso.**"
                else:
                    embed_publico.description += f"\n\n❌ **{self.usuario_advertido.name} fue despojado de sus rangos, pero no encontré el rol exacto llamado `Muted` en el servidor.**"
                    
            except discord.Forbidden:
                embed_publico.description += f"\n\n⚠️ **¡Falta de poder!** No pude gestionar sus roles. Asegúrate de mover mi rol de Neko-chan arriba de todos en los Ajustes del Servidor, pa!"
            except Exception as e:
                embed_publico.description += f"\n\n⚠️ Error al aplicar castigo: `{e}`"

        embed_publico.set_footer(text="El Staff está vigilando... 👀🐾")
        
        for child in self.children:
            child.disabled = True
            
        await interaction.response.edit_message(content="✅ ¡Falta procesada con éxito!", embed=embed_publico, view=self)

    @discord.ui.button(label="Toxicidad 🤬", style=discord.ButtonStyle.danger)
    async def boton_toxicidad(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.registrar_warn(interaction, "Comportamiento tóxico o insultos en el chat.")

    @discord.ui.button(label="Spam / Links 🔗", style=discord.ButtonStyle.secondary)
    async def boton_spam(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.registrar_warn(interaction, "Enviar spam, flood o links no autorizados.")

    @discord.ui.button(label="Falta de respeto 😾", style=discord.ButtonStyle.primary)
    async def boton_respeto(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.registrar_warn(interaction, "Faltarle al respeto a los miembros o al Staff.")

    @discord.ui.button(label="Otro Motivo 🛠️", style=discord.ButtonStyle.success)
    async def boton_otro(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.registrar_warn(interaction, "Incumplir reglas generales del servidor.")


# ==========================================
#  💬 LECTOR DE MENSAJES Y FRASES CLAVE
# ==========================================

@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    # CONTROL DE MENSAJES PRIVADOS (MANDA AL ID DE CONFESIONES)
    if message.guild is None: 
        texto_dm = message.content.lower()
        if texto_dm.startswith("hey neko confiesa"):
            confesion = message.content[17:].strip()
            if not confesion:
                await message.reply("¡Escribe tu chisme completo después del comando, we! No me dejes a medias. 😾")
                return

            canal_publico = bot.get_channel(ID_CANAL_CONFESIONES)
            if canal_publico is None:
                await message.reply("Chale, no pude encontrar el canal de confesiones en el servidor. Avisa al administrador, nya. 😿")
                return
            
            embed_confesion = discord.Embed(
                title="🤫 ¡CONFESIÓN ANÓNIMA DE UN FANTASMA! 🤫",
                description=f'"{confesion}"',
                color=discord.Color.dark_purple()
            )
            embed_confesion.set_footer(text="¿Quién habrá sido? Hagan sus apuestas... 👀🐾")
            embed_confesion.set_thumbnail(url="https://media.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Zpc3F6YjNia281M3h5bXptb3BtOHV4eW9id3V3cHZzdzR4OHp4NyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/Y3bW9vUf89YREANXDi/giphy.gif")
            
            await canal_publico.send(embed=embed_confesion)
            await message.reply("¡Chisme recibido de forma ultra sordeada, papi! Ya lo publiqué en el server sin que nadie sepa que fuiste tú. 😉🐾")
            return
        else:
            await message.reply("Si me hablas por privado, usa: `Hey Neko confiesa [tu chisme secreto]` para mandarlo al servidor de forma anónima, nya! 🤫")
            return

    await bot.process_commands(message)

    texto = message.content.lower()
    nombre_autor = message.author.name.lower()

    # COMANDO INTERACTIVO: ENSEÑAR TODOS LOS COMANDOS
    if "hey neko enseñame los comandos" in texto:
        embed_help = discord.Embed(
            title="🐾 ¡EL MANUAL DEL DESMADRE DE NEKO-CHAN! 🐾",
            description="Aquí tienes todos mis comandos activos en el servidor, we. Úsalos con sabiduría (o para armar el chisme). 😎🔥",
            color=discord.Color.magenta()
        )
        
        cmd_mod = (
            "`Hey Neko dale un warn a @Usuario` -> Mete una falta al historial.\n"
            "`Hey Neko reset warns a @Usuario` -> Perdón celestial (Limpia faltas).\n"
            "`!mute @Usuario` -> Muteo rápido tradicional en voz.\n"
            "`Hey Neko salte de este server` -> Mudanza de emergencia."
        )
        embed_help.add_field(name="👮‍♂️ 👑 S-STAFF EXCLUSIVO (Rosqueque/Bagget999)", value=cmd_mod, inline=False)
        
        cmd_chisme = (
            "`Hey Neko funa a @Usuario` -> Abre panel interactivo para levantar denuncias.\n"
            "`Hey Neko confiesa [chisme]` -> **(Por DM)** Publica secretos de forma 100% anónima."
        )
        embed_help.add_field(name="🚨 🤫 CHISMES, FUNAS Y CONFESIONES", value=cmd_chisme, inline=False)
        
        cmd_fun = (
            "`Hey Neko doxea a @Usuario` -> Saca datos bélicos 100% falsos.\n"
            "`Hey Neko lanza nuke` -> Simula destruir el server (Flojera nivel Roblox).\n"
            "`Hey Neko ruleta rusa` -> Juega con tu suerte. ¿Sobrevivirás, pa?\n"
            "`Hey Neko ship @U1 @U2` -> Calcula el porcentaje de amor de tus compas."
        )
        embed_help.add_field(name="🎮 💥 JUEGOS Y DESMADRE GENERAL", value=cmd_fun, inline=False)
        
        cmd_azar = (
            "`Hey Neko juguemos Neko Neko [Pregunta]` -> **(Charlie Charlie)** Te respondo Sí o No. 🔮\n"
            "`Hey Neko [Afirmación]` -> **(Verdad o Falso)** Te digo si tu frase es real o paja. 🔎\n"
            "`Hey Neko bola 8 [pregunta]` -> Te respondo al puro estilo mexicano.\n"
            "`Hey Neko medidor otaku` -> Escanea qué tan otaku o normie eres.\n"
            "`Hey Neko decide entre [A] o [B]` -> Te ayudo a tomar decisiones difíciles.\n"
            "`Hey Neko tira una moneda` -> Lanza un volado (Águila o Sol).\n"
            "`Hey Neko lanza un dado` -> Gira un dado de 6 caras."
        )
        embed_help.add_field(name="🔮 🎲 AZAR, PREDICCIONES Y NUEVOS JUEGOS", value=cmd_azar, inline=False)

        cmd_ia = (
            "`@Neko-chan [tu mensaje]` -> Plática libre con IA. Respondo de juegos de guerra (War Tycoon), tareas escolares, etc. *(No intentes trabarme).*"
        )
        embed_help.add_field(name="🧠 ✨ INTELIGENCIA ARTIFICIAL INTERACTIVA", value=cmd_ia, inline=False)
        
        embed_help.set_thumbnail(url=bot.user.display_avatar.url)
        embed_help.set_footer(text="Neko-chan se actualiza seguido. ¡Pórtate bien, papi! ~ Nya~ 🐾")
        
        await message.reply(embed=embed_help)
        return

    # 🔮 JUEGO: CHARLIE CHARLIE ("Hey Neko juguemos Neko Neko")
    if "hey neko juguemos neko neko" in texto:
        pregunta = message.content[27:].strip()
        if not pregunta:
            await message.reply("¡Hazme una pregunta clara para el ritual, we! Ejemplo: `Hey Neko juguemos Neko Neko ¿eres real?` 🕯️🐾")
            return
            
        opciones_neko = [
            "✨ **SÍ**... el lápiz se movió clarito, pa. u-uwu",
            "❌ **NO**... ni de broma, mis circuitos dicen que nel.",
            "😼 **SÍ**, pero no mires atrás...",
            "😾 **NO**, deja de andar invocando cosas a la flojera.",
        ]
        
        msg_ritual = await message.reply("✏️📋 *Colocando los lápices cruzados sobre la hoja... Neko Neko, ¿estás ahí?...*")
        await asyncio.sleep(2.0)
        await msg_ritual.edit(content=f"🔮 **Pregunta del Ritual:** *{pregunta}*\n📋 **El espíritu de Neko-chan dice:** {random.choice(opciones_neko)}")
        return

    # 🔎 JUEGO: VERDAD O FALSO ("Hey Neko [afirmación]")
    if texto.startswith("hey neko ") and not any(keyword in texto for keyword in ["funa a", "reset warns", "dale un warn", "salte de", "lanza nuke", "doxea a", "tira una moneda", "lanza un dado", "decide entre", "bola 8", "ship", "ruleta rusa", "medidor otaku", "enseñame los comandos", "juguemos neko neko"]):
        afirmacion = message.content[9:].strip()
        if not afirmacion:
            return
            
        respuestas_vf = [
            "🟢 **¡VERDAD!** La neta sí te la rifaste, eso es 100% real, pa. 😎",
            "🔴 **¡FALSO!** Tremendo invento de la NASA, no te la crees ni tú, we. 😹",
            "🟢 **¡VERDADÍSIMO!** Confirmado por mis fuentes béliscas de War Tycoon. ✨",
            "🔴 **¡FALSÍSIMO!** Estás más alucin que mi racha de victorias, carnal. ❌"
        ]
        
        msg_scan = await message.reply("🔎 *Escaneando tu frase con el detector de mentiras intergaláctico...*")
        await asyncio.sleep(1.5)
        await msg_scan.edit(content=f"📝 **Frase:** *\"{afirmacion}\"*\n🚨 **Resultado:** {random.choice(respuestas_vf)}")
        return

    if "hey neko funa a" in texto:
        if message.mentions:
            usuarios_mencionados = [m for m in message.mentions if m != bot.user]
            if usuarios_mencionados:
                member = usuarios_mencionados[0]
                if member.name.lower() == "rosqueque" or member.name.lower() == "bagget999":
                    await message.reply("¡A mi creador Rosqueque no me lo toca nadie, insensato! Él es mi Dios. 😾👊")
                    return
                if member == message.author:
                    await message.reply("¡No te puedes funar a ti mismo, no seas menso! 😹")
                    return

                view = discord.ui.View()
                boton = discord.ui.Button(label="Llenar Motivo de Funa 📝", style=discord.ButtonStyle.danger)

                async def boton_callback(interaction: discord.Interaction):
                    if interaction.user != message.author:
                        await interaction.response.send_message("¡Tú no iniciaste esta funa, chismoso! Usa la frase tú mismo. 🤫", ephemeral=True)
                        return
                    await interaction.response.send_modal(FunaModal(member))

                boton.callback = boton_callback
                view.add_item(boton)

                await message.reply(f"¿Quieres funar a **{member.name}**? Dale al botón de abajo para poner los motivos, nya. 👇", view=view)
                return
        await message.reply("¡Te falta mencionar a quién quieres funar, we! Ejemplo: `Hey Neko Funa a @Daniel` 🐾")
        return

    if "hey neko reset warns a" in texto:
        if nombre_autor != "rosqueque" and nombre_autor != "bagget999":
            await message.reply("¡Nones, papi! Tú no eres mi creador `Rosqueque` para andar perdonando pecados. No te pases de vivo. 🤫😾")
            return

        if message.mentions:
            usuarios_mencionados = [m for m in message.mentions if m != bot.user]
            if usuarios_mencionados:
                member = usuarios_mencionados[0]
                
                global warns_usuario, roles_guardados
                warns_usuario[member.id] = 0
                
                try:
                    await member.edit(mute=False)
                except:
                    pass

                rol_muted = discord.utils.get(message.guild.roles, name="Muted")
                if rol_muted and rol_muted in member.roles:
                    try:
                        await member.remove_roles(rol_muted, reason="Perdón celestial activado por admin.")
                    except:
                        pass

                rangos_devueltos = False
                if member.id in roles_guardados:
                    try:
                        await member.add_roles(*roles_guardados[member.id], reason="Perdón celestial activado por admin.")
                        del roles_guardados[member.id]
                        rangos_devueltos = True
                    except:
                        pass
                
                try:
                    embed_dm_clear = discord.Embed(
                        title="😇 ¡TU HISTORIAL HA SIDO LIMPIADO! 😇",
                        description=f"Hola, we. El administrador **{message.author.name}** ha reseteado todas tus advertencias.",
                        color=discord.Color.green()
                    )
                    estado_txt = "Ahora tienes **0** warns. Tu cuenta vuelve a estar limpia. "
                    if rangos_devueltos:
                        estado_txt += "¡Y tus rangos originales te han sido restaurados junto con el desmuteo! Pórtate bien, pa. 👍✨"
                    else:
                        estado_txt += "¡Aprovecha la oportunidad y no hagas desmadre, pa! 👍✨"
                        
                    embed_dm_clear.add_field(name="📊 Estado actual:", value=estado_txt, inline=False)
                    embed_dm_clear.set_footer(text="Neko-chan te vigila de compas~ 🐾")
                    await member.send(embed=embed_dm_clear)
                    dm_status = "¡Usuario notificado por DM! 📬"
                except discord.Forbidden:
                    dm_status = "⚠️ No pude enviarle DM (DMs cerrados)."

                embed_reset = discord.Embed(
                    title="😇 ¡PERDÓN CELESTIAL ACTIVADO! 😇",
                    description=f"El administrador {message.author.mention} le ha limpiado el historial completo de advertencias a {member.mention}.",
                    color=discord.Color.green()
                )
                embed_reset.add_field(name="📊 Contador de faltas:", value=f"**{member.name}** regresa a **0/3** warns. ¡Cuenta limpia, we! 😎🌟", inline=True)
                if rangos_devueltos:
                    embed_reset.add_field(name="👑 Rangos:", value="¡Sanción levantada, rol Muted removido y roles reestablecidos! ⚡", inline=True)
                embed_reset.add_field(name="🔔 Notificación:", value=dm_status, inline=False)
                embed_reset.set_footer(text="Borrón y cuenta nueva ~ Nya~ 🐾")
                
                await message.reply(embed=embed_reset)
                return
        await message.reply("¡Te falta mencionar a quién le quieres resetear los warns, we! Ejemplo: `Hey Neko reset Warns a @Wey7773` 🐾")
        return

    if "hey neko dale un warn a" in texto:
        if nombre_autor != "rosqueque" and nombre_autor != "bagget999":
            await message.reply("¡Te la pelas, we! Solo mi creador absoluto `Rosqueque` tiene el poder de usar los warns. No intentes usar mis armas en su contra. 🤫😾")
            return
            
        if message.mentions:
            usuarios_mencionados = [m for m in message.mentions if m != bot.user]
            if usuarios_mencionados:
                member = usuarios_mencionados[0]
                if member.name.lower() == "rosqueque" or member.name.lower() == "bagget999":
                    await message.reply("¿Darle un warn a Rosqueque? Jajaja, estás loco, we. Él me programó, no puedo hacerle nada. 😎")
                    return
                if member == bot.user:
                    await message.reply("¡A mí no me vas a andar dando warns, atrevido! 😾")
                    return

                view_motivos = WarnMotivoView(moderador=message.author, usuario_advertido=member)
                await message.reply(f"👮‍♂️ **Atención Administrador {message.author.name}:** Selecciona el motivo del warn para **{member.name}** en los botones de abajo, nya 👇", view=view_motivos)
                return
        await message.reply("¡Te falta mencionar a quién quieres advertir, we! Ejemplo: `Hey Neko Dale un Warn a @Daniel` 🐾")
        return

    if "hey neko salte de este server" in texto or "hey neko abandona el servidor" in texto:
        if nombre_autor != "rosqueque" and nombre_autor != "bagget999":
            await message.reply("¡Oblígame, prro! 😾 Tú no eres mi creador Rosqueque para darme órdenes de mudanza. Aquí me quedo a echar la hueva. 💅")
            return

        embed_salida = discord.Embed(
            title="👋 ¡NEKO-CHAN SE VA CON SU DIOS! 👋",
            description=f"Mi creador {message.author.mention} me ha ordenado abandonar este lugar. ¡Ahí se ven, sordeados! 🐾✨",
            color=discord.Color.red()
        )
        embed_salida.add_field(name="🚀 Destino:", value="A buscar un server con más nivel en *War Tycoon* o donde sí tengan Whiskas. 😎⚔️", inline=False)
        embed_salida.set_image(url="https://media.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Zpc3F6YjNia281M3h5bXptb3BtOHV4eW9id3V3cHZzdzR4OHp4NyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/Y3bW9vUf89YREANXDi/giphy.gif")
        embed_salida.set_footer(text="Cerrando sesión en este server por orden superior ~ Nya~")

        await message.channel.send(embed=embed_salida)
        await asyncio.sleep(2)
        
        print(f"Me salí del servidor: {message.guild.name} por orden de Rosqueque.")
        await message.guild.leave()
        return

    if "hey neko lanza nuke" in texto:
        embed_nuke = discord.Embed(
            title="⚠️ ¡ALERTA DE SEGURIDAD MÁXIMA! ⚠️",
            description=f"**{message.author.mention} ha activado el protocolo de destrucción masiva.**\n\n"
                        f"Preparando los **9,000 mensajes** destructivos que van a ser lanzados...",
            color=discord.Color.red()
        )
        embed_nuke.set_image(url="https://i.getcomics.info/uploads/posts/2019-11/1572979262_nuclear-alert.gif")
        embed_nuke.set_footer(text="Cargando arsenal cibernético de Neko-chan... 💥")
        
        msg_bomba = await message.reply(embed=embed_nuke)
        
        pasos_cuenta = [
            "🚀 **[5]** Fijando coordenadas satelitales del servidor... No hay vuelta atrás.",
            "🔌 **[4]** Corrompiendo la API de Discord y saltándose la seguridad... Servidor vulnerable.",
            "🔥 **[3]** Calentando motores de la base de datos... Los admins van a llorar.",
            "🚨 **[2]** Carga de spam destructivo al 99%... ¡CORRAN POR SUS VIDAS!",
            "🤯 **[1]** Neko-chan tiene la pata puesta directamente sobre el botón rojo..."
        ]
        
        for paso in pasos_cuenta:
            await asyncio.sleep(2.0)
            embed_nuke.description = f"**{message.author.mention} ha activado el protocolo de destrucción masiva.**\n\n" \
                                     f"Preparando los **9,000 mensajes** destructivos que van a ser lanzados...\n\n{paso}"
            await msg_bomba.edit(embed=embed_nuke)
            
        await asyncio.sleep(2.5)
        
        embed_final = discord.Embed(
            title="💥 ¡¡¡BOOOOOOOOM!!! 💥",
            description="*El misil de spam impactó con éxito en el servidor...*\n\n"
                        "⚠️ **Error 404:** No se destruyó absolutamente nada porque a Neko-chan le dio un buen de flojera borrar los canales y prefiere quedarse echada jugando Roblox. 😼✌️\n\n"
                        "¡Se la creyeron completita, sordeados! 😹✨",
            color=discord.Color.green()
        )
        embed_final.set_image(url="https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Zpc3F6YjNia281M3h5bXptb3BtOHV4eW9id3V3cHZzdzR4OHp4NyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/Y3bW9vUf89YREANXDi/giphy.gif")
        embed_final.set_footer(text="Falsa alarma, sigan en su desmadre ~ Nya~ 🐾")
        
        await msg_bomba.edit(embed=embed_final)
        return

    if "hey neko doxea a" in texto:
        if message.mentions:
            usuarios_mencionados = [m for m in message.mentions if m != bot.user]
            if usuarios_mencionados:
                member = usuarios_mencionados[0]
                if member.name.lower() == "rosqueque" or member.name.lower() == "bagget999":
                    await message.reply("¿Doxxear a mi propio creador? Oblígame prro, yo con Rosqueque no me meto. 🤐🛡️")
                    return
                
                mensaje_carga = await message.reply(f"🤖 *Iniciando protocolo de hackeo ultra secreto en los servidores de la NASA para rastrear a **{member.name}**... Dame un segundo, we...*")
                
                ip_falsa = f"{random.randint(100, 255)}.{random.randint(0, 255)}.{random.randint(10, 99)}.{random.randint(1, 254)}"
                dns_falso = f"sub-fld-{random.randint(10,99)}.totalplay.net.mx"
                lat = f"19.{random.randint(100000, 999999)}"
                lon = f"-98.{random.randint(100000, 999999)}"
                estados_mx = ["Puebla", "CDMX", "Monterrey", "Guadalajara", "Veracruz", "Sinaloa", "Tlaxcala"]
                compas_internet = ["Megacable Infinitum Pro", "Totalplay Fibra Bélica", "Telmex alambres de cobre", "Izzi lento de 20 megas"]
                
                await asyncio.sleep(3)
                
                embed_dox = discord.Embed(
                    title="💥 ¡A REZARLE A DIOSITO, PAPITOS! 💥",
                    description=f"Neko-chan ha extraído exitosamente los datos ultra secretos de {member.mention} vete despidiendo de tu cuenta, we. 💻🔥",
                    color=discord.Color.from_rgb(0, 255, 0)
                )
                embed_dox.add_field(name="🌐 Dirección IP:", value=f"`{ip_falsa}`", inline=True)
                embed_dox.add_field(name="📡 DNS Servidor:", value=f"`{dns_falso}`", inline=True)
                embed_dox.add_field(name="🏠 Ubicación Estimada:", value=f"`Edo. de {random.choice(estados_mx)}, México`", inline=False)
                embed_dox.add_field(name="📶 Proveedor de Internet:", value=f"`{random.choice(compas_internet)}`", inline=True)
                embed_dox.add_field(name="📍 Coordenadas exactas:", value=f"`{lat}, {lon}`", inline=True)
                embed_dox.add_field(name="📦 Datos extra:", value="`Dispositivo: PC de cartón gamer`\n`Racha en War Tycoon: 0 Wins (manco)`", inline=False)
                
                embed_dox.set_thumbnail(url="https://media.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3Zpc3F6YjNia281M3h5bXptb3BtOHV4eW9id3V3cHZzdzR4OHp4NyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/Y3bW9vUf89YREANXDi/giphy.gif")
                embed_dox.set_footer(text="Falsa alarma, es una broma de Neko-chan 🐾 (No se asusten xd)")
                
                await mensaje_carga.edit(content=None, embed=embed_dox)
                return
        await message.reply("¡Te falta poner a quién quieres asustar, we! Ejemplo: `Hey Neko Doxea a @Daniel` 🐾")
        return

    if "hey neko tira una moneda" in texto or "lanzar un volado" in texto:
        resultado = random.choice(["Águila 🦅", "Sol ☀️"])
        msg_moneda = await message.reply("🪙 *Lanzando la moneda al aire... gira y gira, we...*")
        await asyncio.sleep(1.5)
        await msg_moneda.edit(content=f"🪙 ¡Cayó **{resultado}**, papi! uwu")
        return

    if "hey neko lanza un dado" in texto:
        numero = random.randint(1, 6)
        msg_dado = await message.reply("🎲 *Agitando el dado en el cubilete...*")
        await asyncio.sleep(1.5)
        await msg_dado.edit(content=f"🎲 Te cayó un **{numero}**, nya! 🐾")
        return

    if "hey neko decide entre" in texto:
        opciones_texto = message.content.lower().replace("hey neko decide entre", "").strip()
        if " o " in opciones_texto:
            opciones = opciones_texto.split(" o ")
            eleccion = random.choice(opciones).strip()
            await message.reply(f"🔮 Mmm... yo opino que elijas: **{eleccion}**, netas. 😎")
        else:
            await message.reply("¡Ponme las opciones separadas por una 'o', we! Ejemplo: `Hey Neko decide entre JJS o War Tycoon` 🐾")
        return

    if "hey neko bola 8" in texto:
        pregunta = message.content.lower().replace("hey neko bola 8", "").strip()
        if not pregunta:
            await message.reply("¡Hazme una pregunta de verdad, no juegues conmigo, nya! 😾")
            return
            
        respuestas_bola8 = [
            "Simón, sordeado, 100% real. 😎",
            "La neta yo digo que sí, papi. uwu",
            "Claro que sí, rey. Pon las manos al fuego. 🔥",
            "Mmm... lo veo medio confuso, we. Pregúntame al rato. 🤔",
            "Mi cerebro de gato dice que lo vuelvas a intentar. 🐾",
            "Nones, no te hagas ilusiones, we. 😹",
            "Ni volviendo a nacer te pasa eso, pa. 🤐",
            "La neta no, está más muerto que mi racha de victorias. ❌"
        ]
        
        msg_bola = await message.reply("🔮 *Consultando con los astros de internet y moviendo la bola 8...*")
        await asyncio.sleep(1.5)
        await msg_bola.edit(content=f"🔮 **Tu Pregunta:** *{message.content[15:].strip()}*\n🎱 **La Bola 8 dice:** {random.choice(respuestas_bola8)}")
        return

    if "hey neko ship" in texto:
        if len(message.mentions) >= 2:
            usuarios = [u for u in message.mentions if u != bot.user]
            if len(usuarios) >= 2:
                u1 = usuarios[0]
                u2 = usuarios[1]
                
                porcentaje = random.randint(0, 100)
                corazones_rojos = porcentaje // 10
                corazones_negros = 10 - corazones_rojos
                barra = "❤️" * corazones_rojos + "🖤" * corazones_negros
                
                if porcentaje < 30:
                    estado = "Esos dos no se aguantan ni en pintura, chale. 💀❌"
                elif porcentaje < 60:
                    estado = "Hay tensión, se andan mirando de reojo en el chat... 😏👀"
                elif porcentaje < 85:
                    estado = "¡Ufff, aquí hay amor del bueno! Ya cásense, we. 💖💍"
                else:
                    estado = "💖 ¡AMOR SUPREMO BÉLICO! Son el uno para el otro, netas. 🥰👑"
                    
                embed_ship = discord.Embed(
                    title="💘 ¡EL RADAR DEL AMOR DE NEKO-CHAN! 💘",
                    description=f"Vamos a ver qué tanta química hay entre **{u1.name}** y **{u2.name}**... 😏",
                    color=discord.Color.magenta()
                )
                embed_ship.add_field(name="📊 Porcentaje de Compatibilidad:", value=f"**{porcentaje}%**\n`{barra}`", inline=False)
                embed_ship.add_field(name="🔮 Diagnóstico de Neko-chan:", value=estado, inline=False)
                embed_ship.set_footer(text="El amor está en el aire (o no) ~ Nya~ 🐾")
                
                msg_ship = await message.reply("💘 *Calculando compatibilidad amorosa... cruzando datos...*")
                await asyncio.sleep(2)
                await msg_ship.edit(content=None, embed=embed_ship)
                return
        await message.reply("¡Necesitas etiquetar a **dos personas** para poder shippearlas, we! Ejemplo: `Hey Neko ship @Pedro y @Maria` 🐾")
        return

    if "hey neko ruleta rusa" in texto:
        msg_ruleta = await message.reply("🔫 *Cargando una bala en el tambor... girándolo... te lo apuntas a la cabeza, we...* 😰")
        await asyncio.sleep(2.5)
        
        bala = random.randint(1, 6)
        if bala == 3:
            await msg_ruleta.edit(content=f"💥 ¡**PUMMMM**! Te volaste la tapa de los sesos, {message.author.mention}. Te moriste por andar de azaroso, we. 💀❌")
        else:
            await msg_ruleta.edit(content=f"¡*Click*! 🌬️ El arma estaba vacía. Te salvaste por esta vez, {message.author.mention}. Qué buena suerte, papi. 😎🍀")
        return

    if "hey neko medidor otaku" in texto:
        member = message.author
        if message.mentions:
            usuarios_mencionados = [m for m in message.mentions if m != bot.user]
            if usuarios_mencionados:
                member = usuarios_mencionados[0]
                
        porcentaje_otaku = random.randint(0, 100)
        
        if porcentaje_otaku < 25:
            diagnostico_otaku = "Hueles a jabón de menta y bañado de tres veces al día. Todo un normie que toca pasto a diario. 🧼🌿"
        elif porcentaje_otaku < 60:
            diagnostico_otaku = "Te ves anime de temporada y te sabes los nombres de los Akatsuki, pero todavía disimulas bien en la calle. 👍⛩️"
        elif porcentaje_otaku < 85:
            diagnostico_otaku = "Nivel de Otaku Peligroso. Tienes pósters en tu cuarto, debates de escalas de poder de Gojo contra Sukuna y ya se te olvidó a qué huele el desodorante. 😾💥"
        else:
            diagnostico_otaku = "👑 ¡OTAKU SUPREMO INTERGALÁCTICO! Tu foto de perfil es una waifu kawaii, hablas diciendo 'nya' en la vida real y la luz del sol te quema los ojos. Ve a tocar pasto urgeeeente, we. 💀🖤"

        embed_otaku = discord.Embed(
            title="⛩️ ¿QUÉ TAN OTAKU ERES, WE? ⛩️",
            description=f"Escaneando el historial de anime y el olor a humedad de {member.mention}... 🔍",
            color=discord.Color.green()
        )
        embed_otaku.add_field(name="📊 Escala Otaku:", value=f"**{porcentaje_otaku}% Otaku**", inline=False)
        embed_otaku.add_field(name="🧐 Veredicto de Neko-chan:", value=diagnostico_otaku, inline=False)
        embed_otaku.set_footer(text="Análisis de ADN de anime completado ~ Nya~ 🐾")
        
        await message.reply(embed=embed_otaku)
        return

    if bot.user.mentioned_in(message):
        async with message.channel.typing():
            try:
                response = model.generate_content(message.content)
                if response.text:
                    await message.reply(response.text)
                else:
                    await message.reply("¡Chale, me dio un error el cerebro, papi! Intenta otra vez. 😿")
            except Exception as e:
                print(f"ERROR EN LA API: {e}")
                await message.reply("¡Uff, we! Mi cerebro de IA se saturó por completo. ¡Dame un segundito y vuelve a saludarme! 🐾")

@bot.command()
@commands.has_permissions(manage_messages=True)
async def mute(ctx, member: discord.Member):
    try:
        await member.edit(mute=True)
        await ctx.send(f"¡{member.name} fue silenciado por portarse mal, nya! 🐾")
    except discord.Forbidden:
        await ctx.send("¡Nya~! No tengo permisos suficientes para silenciar a este miembro. ¡Revisa mis roles, papi! 😿")

bot.run(DISCORD_TOKEN)
