import discord
from discord.ext import commands
from discord import app_commands
import requests
import httpx
from functools import cached_property

intents = discord.Intents.default()

bot = commands.Bot(intents=intents, command_prefix='.')
application_emojis = None

DOMAIN = 'https://combocodex.com'

DELETE_AFTER = 30
COLOR_BASE = discord.Color(int("239063", 16))
COLOR_SUCCESS = discord.Color(int("91db69", 16))
COLOR_ERROR = discord.Color(int("e83b3b", 16))
SITE_UPLOAD_EMOJI = '🌐'
DISCORD_UPLOAD_EMOJI = '🔼'

INVITE_LINK = 'https://discord.com/oauth2/authorize?client_id=1086175083107717150'

UPLOAD_GUILDS = [discord.Object(id=612653706730668033), discord.Object(id=338425553935925250)]


@bot.event
async def on_ready():
    await bot.tree.sync()
    for guild in UPLOAD_GUILDS:
        print(f'syncing guild: {guild.id}')
        try:
            await bot.tree.sync(guild=guild)
        except:
            print(f'Unable to sync guild: {guild.id}')
    print('Creating httpx client')
    global client
    client = httpx.AsyncClient()
    global combocodex
    combocodex = bot.get_guild(612653706730668033)
    global trusted_role
    trusted_role = combocodex.get_role(1169793321779089438)
    global submissions_channel
    submissions_channel = combocodex.get_channel(614586175189155840)
    global logging_channel
    logging_channel = combocodex.get_channel(1349496200956739645)
    global application_emojis
    application_emojis = await bot.fetch_application_emojis()

@bot.event
async def on_disconnect():
    print('Disconnecting...')
    if client:
        print('Closing httpx client')
        await client.aclose()

@bot.event
async def on_resumed():
    print('Resuming...')
    global client
    client = httpx.AsyncClient()

def build_url(path):
    url = DOMAIN + '/api' + path
    return url

def build_payload(interaction: discord.Interaction | commands.Context, **kwargs):
    kwargs['discord_id'] = interaction.user.id if isinstance(interaction, discord.Interaction) else interaction.author.id
    return kwargs

def md_bullets(items) -> str:
    return '\n'.join([f'- {item}' for item in items])

def md_inline(items) -> str:
    return ' | '.join(items)

@bot.tree.command(name='link', description='Link your discord account to a ComboCodex account', guilds=UPLOAD_GUILDS)
async def link(interaction: discord.Interaction, username: str, password: str):
    url = build_url('/link/')
    payload = build_payload(interaction, username=username, password=password)
    response = await client.post(url, data=payload)
    response = response.json()
    await interaction.response.send_message(response['message'], ephemeral=True)

class Legend:
    def __init__(self, id, name):
        self.id = id
        self.name = name

    @cached_property
    def emoji(self):
        return discord.utils.get(application_emojis, name=self.name.lower().replace(' ', ''))


class Weapon:
    def __init__(self, id, name):
        self.id = id
        self.name = name

    @cached_property
    def emoji(self):
        return discord.utils.get(application_emojis, name=self.name.lower().replace(' ', ''))

legend_data = {legend['name'].lower(): legend for legend in requests.get(build_url('/legends/')).json()}
legend_aliases = {
    'qbb': 'qinghua',
    'qinghua and baobao': 'qinghua',
    'zuva': 'king zuva',
    'roland': 'sir roland',
    'vraxx': 'lord vraxx'
}
weapon_data = {weapon['name'].lower(): weapon for weapon in requests.get(build_url('/weapons/')).json()}
weapon_aliases = {
    'boots': 'battle boots',
    'gaunts': 'gauntlets',
    'guns': 'blasters'
}

legends = {legend['name'].lower(): Legend(id=legend['id'], name=legend['name']) for legend in requests.get(build_url('/legends/')).json()}
weapons = {weapon['name'].lower(): Weapon(id=weapon['id'], name=weapon['name']) for weapon in requests.get(build_url('/weapons/')).json()}

@bot.tree.command(name='invite', description='Provides a link to invite this bot to your server')
async def invite(interaction: discord.Interaction):
    await interaction.response.send_message(f'Click the link below to invite ComboCodex to your server\n{INVITE_LINK}')

def resolve_legend(legend_name):
    return legends.get(legend_name.lower()) if legend_name is not None else legend_name

def resolve_weapon(weapon_name):
    return weapons.get(weapon_name.lower()) if weapon_name is not None else weapon_name

async def legend_autocomplete(interaction: discord.Interaction, current: str):
    if len(current) < 2:
        return []

    return [
        app_commands.Choice(name=legend.name, value=legend.name)
        for legend in legends.values()
        if current.lower() in legend.name.lower()
    ][:25]

async def weapon_autocomplete(interaction: discord.Interaction, current: str):
    return [
        app_commands.Choice(name=weapon.name, value=weapon.name)
        for weapon in weapons.values()
        if current.lower() in weapon.name.lower()
    ][:25]

class ErrorView(discord.ui.LayoutView):
    header = 'Operation Errors'
    def __init__(self, exceptions):
        super().__init__()
        self.exceptions = exceptions
        self.exception_content = self.get_exception_content()
        self.text_content = self.get_text_content()
        self.render()

    def get_exception_content(self):
        return md_bullets(self.exceptions)

    def get_text_content(self):
        return f'## {self.header}\n{self.exception_content}'

    def render(self):
        self.clear_items()
        container = discord.ui.Container(accent_color=COLOR_ERROR)
        container.add_item(discord.ui.TextDisplay(self.text_content))
        self.add_item(container)

class SearchCombo:
    def __init__(self, data):
        self.data = data
        self.id = self.data.get('id')
        self.get_legends_weapons()
        self.video = self.data.get('video')
        self.views = self.data.get('views')
        self.created_on = self.data.get('created_on')
        self.legend_one, self.weapon_one, self.legend_two, self.weapon_two = self.get_legends_weapons()
        self.users = self.get_users()
        self.name = self.get_name()
        self.display_name = self.get_display_name()
        self.url = self.get_absolute_url()

    def get_legends_weapons(self):
        legend_one = self.data['legend_one']
        weapon_one = self.data['weapon_one']
        legend_two = self.data['legend_two']
        weapon_two = self.data['weapon_two']
        legend_one = legends.get(legend_one.get('name').lower())
        weapon_one = weapons.get(weapon_one.get('name').lower())
        legend_two = legends.get(legend_two.get('name').lower())
        weapon_two = weapons.get(weapon_two.get('name').lower())
        return legend_one, weapon_one, legend_two, weapon_two

    def get_users(self):
        users = [user.get('username') for user in self.data.get('users')]
        return users

    def get_name(self):
        return f'{self.legend_one} {self.weapon_one} | {self.legend_two} {self.weapon_two}'

    def get_display_name(self):
        return f'{self.legend_one.emoji}{self.weapon_one.emoji}  {self.legend_two.emoji}{self.weapon_two.emoji}'

    def get_absolute_url(self):
        return DOMAIN + self.data.get('url')

    def __str__(self):
        return self.name

def get_message_link(message: discord.Message):
    return f'https://discord.com/channels/{message.guild.id}/{message.channel.id}/{message.id}'

combocodex = None
trusted_role = None
submissions_channel = None
logging_channel = None
client = None

def parse_legends_weapons(string: str, content_type='video'):
    message = string.lower().replace('_', ' ').replace('-', ' ').replace('+', ' ').replace('(', '').replace(')', '').replace('[', '').replace(']', '').replace('{', '').replace('}', '').replace(',', '')
    parsed_message = f' {message} '

    try:
        legend_names = []
        all_legends = list(legend_data.keys()) + list(legend_aliases.keys())
        for legend_name in sorted(all_legends, key=len, reverse=True):
            target_legend = f' {legend_name} '
            while target_legend in parsed_message:
                legend_names.append(legend_name)
                parsed_message = parsed_message.replace(legend_name, '', 1)
        legend_names.sort(key=message.find)
        legend_names = [legend_aliases.get(legend_name, legend_name) for legend_name in legend_names]
    except Exception as e:
        print(e)
        raise Exception(f'Error parsing legend names from your {content_type}!')

    try:
        legend_names = legend_names[:2]
        legend_one, legend_two = legend_names[0], legend_names[1]
    except IndexError as e:
        print(e)
        raise Exception(f'Was not able to count two legends from your {content_type}!')

    try:
        weapon_names = []
        all_weapons = list(weapon_data.keys()) + list(weapon_aliases.keys())
        for weapon_name in sorted(all_weapons, key=len, reverse=True):
            target_weapon = f' {weapon_name} '
            while target_weapon in parsed_message:
                weapon_names.append(weapon_name)
                parsed_message = parsed_message.replace(weapon_name, '', 1)
        weapon_names.sort(key=message.find)
        weapon_names = [weapon_aliases.get(weapon_name, weapon_name) for weapon_name in weapon_names]
    except Exception as e:
        print(e)
        raise Exception(f'Error parsing weapon names from your {content_type}!')

    try:
        weapon_names = weapon_names[:2]
        weapon_one, weapon_two = weapon_names[0], weapon_names[1]
    except IndexError as e:
        print(e)
        raise Exception(f'Was not able to count two weapons from your {content_type}!')

    legend_one = legends.get(legend_one.lower())
    weapon_one = weapons.get(weapon_one.lower())
    legend_two = legends.get(legend_two.lower())
    weapon_two = weapons.get(weapon_two.lower())
    return legend_one, weapon_one, legend_two, weapon_two



class SiteUploadResult:
    def __init__(self, combo, response=None, exceptions=None):
        self.combo = combo
        self.exceptions = exceptions if exceptions is not None else []
        self.response = response
        self.url = None

        if self.response:
            self.get_exceptions()

        if self.success:
            self.url = self.get_absolute_url()

    def get_exceptions(self):
        if self.response and self.response.status_code != 200:
            self.exceptions.append('Issue uploading your combo to the site')

    def get_absolute_url(self):
        return DOMAIN + f'/combos/{self.response.json().get('combo')}'

    @property
    def success(self):
        return not self.exceptions


class DiscordUploadResult:
    def __init__(self, combo, messages=[], exceptions=None):
        self.combo = combo
        self.exceptions = exceptions if exceptions is not None else []
        self.messages = messages

    @property
    def success(self):
        return not self.exceptions


class UploadCombo:
    def __init__(self, manager: 'UploadManager', video: discord.Attachment):
        self.manager = manager
        self.interaction = self.manager.interaction
        self.message = self.manager.message
        self.users = self.manager.users
        self.video = video
        self.parsed_from = None
        self.exceptions = []
        self.parse_legends_weapons()
        self.site_upload = None
        self.discord_upload = None

        if not self.exceptions:
            self.name = self.get_name()

    def get_name(self):
        return f'{self.legend_one} {self.weapon_one} | {self.legend_two} {self.weapon_two}'

    async def get_display_name(self):
        try:
            return f'{self.legend_one.emoji}{self.weapon_one.emoji}  {self.legend_two.emoji}{self.weapon_two.emoji}'
        except Exception:
            return self.video.filename

    def parse_legends_weapons(self):
        try:
            parsed_items = parse_legends_weapons(self.video.filename.split('.')[0], content_type='video')
            self.legend_one, self.weapon_one, self.legend_two, self.weapon_two = parsed_items
            self.parsed_from = 'video'
            return
        except Exception as e:
            video_exception = e
            print(e)

        if not self.manager.can_parse_from_message:
            self.exceptions.append(video_exception)
            return

        try:
            parsed_items = parse_legends_weapons(self.message.clean_content, content_type='message')
            self.legend_one, self.weapon_one, self.legend_two, self.weapon_two = parsed_items
            self.parsed_from = 'message'
        except Exception as e:
            print(e)
            self.exceptions.append(e)

    async def upload_to_site(self):
        if self.exceptions:
            return

        user_one = self.users[0]
        user_one_id = user_one.id if user_one is not None else 0
        user_one_name = user_one.name if user_one is not None else ''
        user_two = self.users[1]
        user_two_id = user_two.id if user_two is not None else 0
        user_two_name = user_two.name if user_two is not None else ''
        video = await self.video.read()
        payload = build_payload(
            interaction=self.interaction,
            legend_one=self.legend_one.id,
            weapon_one=self.weapon_one.id,
            legend_two=self.legend_two.id,
            weapon_two=self.weapon_two.id,
            user_one_id=user_one_id,
            user_one_name=user_one_name,
            user_two_id=user_two_id,
            user_two_name=user_two_name
        )
        result = None
        try:
            response = await client.post(build_url('/combos/submit/'), data=payload, files={'video': ('video.mp4', video)}, timeout=300)
            result = SiteUploadResult(self, response)
        except Exception as e:
            print(e)
            exception = 'Unable to send your combo to the website'
            result = SiteUploadResult(self, exceptions=[exception])

        self.site_upload = result
        if self.site_upload.success:
            await self.message.add_reaction(SITE_UPLOAD_EMOJI)

    async def upload_to_discord(self):
        if self.exceptions:
            return
        if trusted_role not in self.manager.interaction.user.roles:
            return
        server = combocodex
        legends = [self.legend_one.name.lower(), self.legend_two.name.lower()]
        weapons = [self.weapon_one.name.lower(), self.weapon_two.name.lower()]
        channel_weapons = []
        channel_legends = []
        for i, weapon in enumerate(weapons):
            if weapon == 'battle boots':
                weapon = 'boots'
            elif weapon == 'gauntlets':
                weapon = 'gaunts'
            channel_weapons.append(weapon)
        for i, legend in enumerate(legends):
            if legend == 'qinghua and baobao':
                legend = 'qinghua'
            channel_legends.append(legend)
        channels = []
        try:
            if channel_legends[0] == 'universal' and channel_legends[1] == 'universal':
                channels = [discord.utils.get(server.channels, name=f'{channel_weapons[0]}-universals'), discord.utils.get(server.channels, name=f'{channel_weapons[1]}-universals')]
                if channels[0] == channels [1]:
                    channels = [channels[0]]
            elif channel_weapons[0] == channel_weapons[1]:
                channels = [discord.utils.get(server.channels, name=f'dual-{channel_weapons[1]}')]
            else:
                channels = [discord.utils.get(server.channels, name=f'{channel_weapons[0]}-{channel_weapons[1]}'), discord.utils.get(server.channels, name=f'{channel_weapons[1]}-{channel_weapons[0]}')]
            channels = [channel for channel in channels if channel is not None]
        except Exception:
            self.discord_upload = DiscordUploadResult(self, exceptions=['Unable to locate the proper channels to upload to!'])
            return
        sent_messages = []
        for channel in channels:
            video = await self.video.to_file()
            sent_message = await channel.send(file=video)
            sent_messages.append(sent_message)

        self.discord_upload = DiscordUploadResult(self, messages=sent_messages)
        if self.discord_upload.success:
            await self.message.add_reaction(DISCORD_UPLOAD_EMOJI)


    async def get_container(self):
        if not self.exceptions and self.site_upload is None and self.discord_upload is None:
            return

        container = discord.ui.Container()
        header_legends_weapons = f'## {await self.get_display_name()}'
        if self.exceptions:
            container.add_item(discord.ui.TextDisplay(header_legends_weapons))
            container.add_item(discord.ui.TextDisplay((f'### Operation Errors\n{md_bullets(self.exceptions)}')))
            container.accent_color = COLOR_ERROR
            return container
        parsed_content = None
        if self.parsed_from == 'video':
            parsed_content = f'Parsed from "{self.video.filename}"'
        elif self.parsed_from == 'message':
            parsed_content = f'Parsed from "{self.message.clean_content}"'
        header_content = f'{header_legends_weapons}\n-# {parsed_content}'
        operation_texts = []
        if self.site_upload:
            operation_header = f'**{SITE_UPLOAD_EMOJI} Site:**'
            operation_text = None
            if not self.site_upload.success:
                operation_status = 'Failed'
                operation_exceptions = md_inline(self.site_upload.exceptions)
                operation_text = f'{operation_status}\n-# {operation_exceptions}'
            else:
                operation_status = f'Success!'
                operation_link = f'[View here]({self.site_upload.url})'
                operation_text = f'{operation_status}\n-# {operation_link}'
            operation_text = f'{operation_header} {operation_text}'
            operation_texts.append(operation_text)
        if self.discord_upload:
            operation_header = f'**{DISCORD_UPLOAD_EMOJI} Discord:**'
            if self.discord_upload.exceptions:
                operation_status = 'Failed'
                operation_exceptions = md_inline(self.discord_upload.exceptions)
                operation_text = f'{operation_status}\n-# {operation_exceptions}'
            else:
                operation_status = 'Success!'
                operation_links = md_inline([message.channel.mention for message in self.discord_upload.messages])
                operation_text = f'{operation_status}\n-# {operation_links}'
            operation_text = f'{operation_header} {operation_text}'
            operation_texts.append(operation_text)
        operation_content = '\n\n'.join(operation_texts)
        container.add_item(discord.ui.TextDisplay(f'{header_content}\n\n{operation_content}'))
        container.accent_color = COLOR_BASE
        return container

class ConfirmView(discord.ui.LayoutView):
        navigation = discord.ui.ActionRow()

        def __init__(self, header: str = 'Notice', body: str = 'Please confirm'):
            super().__init__(timeout=60)
            self.header = header
            self.body = body
            self.confirmed = False
            self.render()

        @navigation.button(label='Yes', style=discord.ButtonStyle.success)
        async def confirm_button(self, interaction: discord.Interaction, button: discord.ui.Button):
            await interaction.response.defer()
            self.confirmed = True
            self.stop()

        @navigation.button(label='No', style=discord.ButtonStyle.danger)
        async def decline_button(self, interaction: discord.Interaction, button: discord.ui.Button):
            await interaction.response.defer()
            self.confirmed = False
            self.stop()

        def render(self):
            self.clear_items()
            container = discord.ui.Container(accent_color=COLOR_BASE)
            container.add_item(discord.ui.TextDisplay(f'## {self.header}\n{self.body}'))
            container.add_item(self.navigation)
            self.add_item(container)

async def get_confirmation(message: discord.Message, header: str, body: str = 'Please confirm') -> bool:
    view = ConfirmView(header, body)
    await message.edit(view=view)
    timed_out = await view.wait()
    if timed_out or not view.confirmed:
        return False
    return True

class LoadingView(discord.ui.LayoutView):
    def __init__(self, header, body):
        super().__init__(timeout=None)
        self.header = header
        self.body = body
        self.render()

    def render(self):
        self.clear_items()
        container = discord.ui.Container(accent_color=COLOR_BASE)
        container.add_item(discord.ui.TextDisplay(f'## {self.header}\n{self.body}'))
        self.add_item(container)

    def edit(self, header, body):
        self.header = header
        self.body = body
        self.render()

class UploadManager:
    def __init__(self, interaction: discord.Interaction, message=discord.Message):
        self.interaction = interaction
        self.message = message
        self.exceptions = []
        self.videos = self.get_videos()
        self.users = self.get_users()
        self.combos = self.get_combos()
        self.notices = []
        self.can_parse_from_message = len(self.videos) == 1
        self.operation_message = None
        self.loading_view = None

        if len(self.videos) == 0:
            self.exceptions.append('No videos found in message to upload')

    async def start(self):
        self.loading_view = LoadingView('Uploading your combos', 'Please be patient, this make take a while...')
        response = await self.interaction.response.send_message(view=self.loading_view)
        self.operation_message = response.resource

    @property
    def has_multiple_videos(self):
        return len(self.videos)

    def get_videos(self):
        videos = [attachment for attachment in self.message.attachments if attachment.content_type.startswith('video')]
        return videos

    def get_users(self):
        mentions = (self.message.mentions + [None, None])[:2]
        return mentions

    def get_combos(self):
        combos = []
        for video in self.videos:
            combo = UploadCombo(self, video)
            combos.append(combo)
        return combos

    async def upload_to_site(self):
        if self.is_uploaded_to_site:
            confirmation = await get_confirmation(self.operation_message, 'Notice', 'This submission has been flagged as uploaded to the site. Would you like to re-upload?')
            if confirmation:
                ...
            else:
                self.notices.append(f'Skipped uploading to site, message already marked with {SITE_UPLOAD_EMOJI}')
                return

        self.loading_view.edit(f'{SITE_UPLOAD_EMOJI} Uploading to the site', f'Processed 0 of {len(self.combos)} combos')
        await self.operation_message.edit(view=self.loading_view)
        for processed, combo in enumerate(self.combos, start=1):
            await combo.upload_to_site()
            self.loading_view.edit(f'{SITE_UPLOAD_EMOJI} Uploading to the site', f'Processed {processed} of {len(self.combos)}')
            await self.operation_message.edit(view=self.loading_view)

    async def upload_to_discord(self):
        if trusted_role not in self.interaction.user.roles:
            self.notices.append('Skipped uploading to discord. Only trusted users can upload direclty to discord.')
            return

        if self.is_uploaded_to_discord:
            confirmation = await get_confirmation(self.operation_message, 'Notice', 'This submission has been flagged as uploaded to the discord. Would you like to re-upload?')
            if confirmation:
                ...
            else:
                self.notices.append(f'Skipped uploading to discord, message already marked with {DISCORD_UPLOAD_EMOJI}')
                return


        self.loading_view.edit(f'{DISCORD_UPLOAD_EMOJI} Uploading to the discord', f'Processed 0 of {len(self.combos)} combos')
        await self.operation_message.edit(view=self.loading_view)
        for processed, combo in enumerate(self.combos, start=1):
            await combo.upload_to_discord()
            self.loading_view.edit(f'{DISCORD_UPLOAD_EMOJI} Uploading to the discord', f'Processed {processed} of {len(self.combos)}')
            await self.operation_message.edit(view=self.loading_view)

    @property
    def is_uploaded_to_site(self):
        return any(str(reaction.emoji) == SITE_UPLOAD_EMOJI for reaction in self.message.reactions)

    @property
    def is_uploaded_to_discord(self):
        return any(str(reaction.emoji) == DISCORD_UPLOAD_EMOJI for reaction in self.message.reactions)

    async def get_view(self):
        if self.exceptions:
            view = ErrorView(self.exceptions)
            return view

        view = discord.ui.LayoutView()
        if self.notices:
            container = discord.ui.Container(accent_color=COLOR_BASE)
            header_content = '## Notices'
            notice_content = md_bullets(self.notices)
            container.add_item(discord.ui.TextDisplay(f'{header_content}\n{notice_content}'))
            view.add_item(container)

        containers = []
        for combo in self.combos:
            container = await combo.get_container()
            if container is not None:
                containers.append(container)
        for container in containers:
            view.add_item(container)

        return view

@bot.tree.context_menu(name='Upload', guilds=UPLOAD_GUILDS)
async def upload(interaction: discord.Interaction, message: discord.Message):
    manager = UploadManager(interaction, message)
    await manager.start()
    await manager.upload_to_site()
    await manager.upload_to_discord()
    view = await manager.get_view()
    await interaction.edit_original_response(view=view)


class SearchComboView(discord.ui.LayoutView):
    navigation = discord.ui.ActionRow()

    def __init__(self, manager, message: discord.InteractionMessage=None):
        super().__init__(timeout=900)
        self.manager = manager
        self.combos = self.manager.combos
        self.length = len(self.combos)
        self.index = 0
        self.link_button = None
        self.render()
        self.message = message

    async def on_timeout(self):
        if self.manager.operation_message is None:
            return

        self.clear_items()
        container = discord.ui.Container(
            discord.ui.TextDisplay('### This ineraction has timed out. Please request another.')
        )
        self.add_item(container)
        await self.manager.operation_message.edit(view=self)

    @property
    def combo(self):
        return self.combos[self.index]

    @property
    def header(self):
        return f'{self.index + 1} of {self.length} Combos'

    @property
    def footer(self):
        rows = []
        if self.combo.users:
            rows.append('Created by ' + ' and '.join([f'**{user}**' for user in self.combo.users]))
        rows.append(f'-# **{self.combo.views}** Views | Created on **{self.combo.created_on}**')
        text_content = '\n'.join(rows)
        return text_content

    def render(self):
        self.clear_items()
        container = discord.ui.Container(accent_color=COLOR_BASE)
        if self.length == 0:
            container.add_item(discord.ui.TextDisplay('## No Combos Found'))
            self.add_item(container)
            return

        if self.length > 1:
            container.add_item(discord.ui.TextDisplay(f'-# {self.header}'))

        self.link_button = discord.ui.Button(style=discord.ButtonStyle.link, label='Open', url=self.combo.url)

        container.add_item(
            discord.ui.Section(
                discord.ui.TextDisplay(f'# {self.combo.display_name}'),
                accessory=self.link_button
            )
        )
        container.add_item(discord.ui.MediaGallery(discord.MediaGalleryItem(self.combo.video)))
        container.add_item(discord.ui.TextDisplay(f'{self.footer}'))

        if self.length > 1:
            container.add_item(discord.ui.Separator(spacing=discord.SeparatorSpacing.large))
            container.add_item(self.navigation)

        self.add_item(container)

    @navigation.button(label='First', style=discord.ButtonStyle.secondary)
    async def button_first(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.index = 0
        self.render()
        await interaction.response.edit_message(view=self)

    @navigation.button(label='Back', style=discord.ButtonStyle.secondary)
    async def button_back(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.index -= 1
        if self.index < 0:
            self.index = self.length - 1
        self.render()
        await interaction.response.edit_message(view=self)

    @navigation.button(label='Next', style=discord.ButtonStyle.secondary)
    async def button_next(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.index += 1
        if self.index >= self.length:
            self.index = 0
        self.render()
        await interaction.response.edit_message(view=self)

    @navigation.button(label='Last', style=discord.ButtonStyle.secondary)
    async def button_last(self, interaction: discord.Interaction, button: discord.ui.Button):
        self.index = self.length - 1
        self.render()
        await interaction.response.edit_message(view=self)

class SearchManager:
    def __init__(self, interaction: discord.Interaction, legend_one=None, weapon_one=None, legend_two=None, weapon_two=None):
        self.interaction = interaction
        self.exceptions = []
        self.legend_one = resolve_legend(legend_one)
        self.weapon_one = resolve_weapon(weapon_one)
        self.legend_two = resolve_legend(legend_two)
        self.weapon_two = resolve_weapon(weapon_two)
        self.combos = []
        self.operation_message = None
        self.response = None
        self.combos = None

    async def start(self):
        self.loading_view = LoadingView('Searching for combos', 'Please wait...')
        response = await self.interaction.response.send_message(view=self.loading_view)
        message = response.resource
        self.operation_message = message.channel.get_partial_message(message.id)

    async def search(self):
        try:
            url = build_url('/combos/search/')
            legends = [legend.id for legend in [self.legend_one, self.legend_two] if legend is not None]
            weapons = [weapon.id for weapon in [self.weapon_one, self.weapon_two] if weapon is not None]
            self.response = await client.get(url, params={'legends': legends, 'weapons': weapons}, timeout=300)
            self.combos = self.get_combos()
            return self.combos
        except Exception as e:
            print(e)
            self.exceptions.append('There was an error communicating with the website')
            return None

    def get_combos(self):
        combos = []
        if self.response is None:
            return combos

        combo_data = self.response.json()
        for combo in combo_data:
            combos.append(SearchCombo(combo))

        return combos

    def get_view(self):
        if self.exceptions:
            view = ErrorView(self.exceptions)
            return view

        view = SearchComboView(self)
        return view


@bot.tree.command(name='search', description='Search team combos straight from the codex. Nothing is required.')
@discord.app_commands.autocomplete(
    legend_one=legend_autocomplete,
    legend_two=legend_autocomplete,
    weapon_one=weapon_autocomplete,
    weapon_two=weapon_autocomplete
)
async def search(interaction: discord.Interaction, legend_one: str=None, weapon_one: str=None, legend_two: str=None, weapon_two: str=None):
    manager = SearchManager(interaction, legend_one, weapon_one, legend_two, weapon_two)
    await manager.start()
    await manager.search()
    view = manager.get_view()
    message = await interaction.edit_original_response(view=view)
    if isinstance(view, SearchComboView):
        view.message = message

class RandomManager:
    def __init__(self, interaction: discord.Interaction, count: int = 1, legend_one=None, weapon_one=None, legend_two=None, weapon_two=None):
        self.interaction = interaction
        self.count = count
        self.exceptions = []
        self.legend_one = resolve_legend(legend_one)
        self.weapon_one = resolve_weapon(weapon_one)
        self.legend_two = resolve_legend(legend_two)
        self.weapon_two = resolve_weapon(weapon_two)
        self.combos = []
        self.operation_message = None
        self.response = None
        self.combos = None

    async def start(self):
        self.loading_view = LoadingView('Getting random combo(s)', 'Please wait a moment. This may take a while depending on the amount of results...')
        response = await self.interaction.response.send_message(view=self.loading_view)
        message = response.resource
        self.operation_message = message.channel.get_partial_message(message.id)

    async def random(self):
        try:
            url = build_url('/combos/random/')
            legends = [legend.id for legend in [self.legend_one, self.legend_two] if legend is not None]
            weapons = [weapon.id for weapon in [self.weapon_one, self.weapon_two] if weapon is not None]
            self.response = await client.get(url, params={'legends': legends, 'weapons': weapons, 'count': self.count}, timeout=300)
            self.combos = self.get_combos()
            return self.combos
        except Exception as e:
            print(e)
            self.exceptions.append('There was an error communicating with the website')
            return None

    def get_combos(self):
        combos = []
        if self.response is None:
            return combos

        combo_data = self.response.json()
        for combo in combo_data:
            combos.append(SearchCombo(combo))

        return combos

    def get_view(self):
        if self.exceptions:
            view = ErrorView(self.exceptions)
            return view

        view = SearchComboView(self)
        return view

@bot.tree.command(name='random', description='Get random combos from ComboCodex')
async def random(interaction: discord.Interaction, count: int = 1, legend_one: str | None = None, weapon_one: str | None = None, legend_two: str | None = None, weapon_two: str | None = None):
    manager = RandomManager(interaction, count, legend_one, weapon_one, legend_two, weapon_two)
    await manager.start()
    await manager.random()
    view = manager.get_view()
    await interaction.edit_original_response(view=view)

bot.run(DISCORD_TOKEN)