from django.core.management.base import BaseCommand

from accounts.models import Follow, User
from posts.models import Post, Reaction
from posts.services import sync_post_hashtags

DEMO_PASSWORD = "birdter-demo"

USERS = (
    (
        "alex",
        "Alex",
        "Django-разработчик. Собираю полезные продукты и делюсь процессом.",
    ),
    (
        "lina",
        "Lina Park",
        "UI/UX, типографика и маленькие детали, которые меняют продукт.",
    ),
    ("max", "Max Reed", "Пишу о Python, open source и инженерной культуре."),
    ("sophie", "Sophie", "Наука, игры и необычные цифровые миры."),
)

POSTS = (
    (
        "alex",
        "BIRDTER постепенно превращается в настоящую социальную сеть. #django #webdev",
    ),
    (
        "lina",
        "Хороший интерфейс не отвлекает от мысли — он помогает ей звучать. #design #ux",
    ),
    (
        "max",
        "Сегодня разбирался с индексами и снова убедился: измеряйте до оптимизации. #python #backend",
    ),
    (
        "sophie",
        "Какая игра лучше всего рассказывает историю через окружение? #games #discussion",
    ),
    (
        "alex",
        "Сделал персональную ленту: свои публикации плюс авторы, на которых вы подписаны. #django",
    ),
    (
        "lina",
        "Бирюзовый акцент работает особенно хорошо, когда интерфейс остаётся спокойным. #design",
    ),
    (
        "max",
        "Небольшой тест сегодня может сэкономить большой вечер завтра. #testing #python",
    ),
    (
        "sophie",
        "Иногда самые интересные тренды начинаются с одного точного вопроса. #community",
    ),
)


class Command(BaseCommand):
    help = "Создаёт демонстрационные аккаунты и публикации для BIRDTER."

    def handle(self, *args, **options):
        users = {}
        for username, display_name, bio in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"display_name": display_name, "bio": bio},
            )
            if created:
                user.set_password(DEMO_PASSWORD)
                user.save(update_fields=("password",))
            users[username] = user

        for follower, following in (
            ("alex", "lina"),
            ("alex", "max"),
            ("lina", "alex"),
            ("max", "alex"),
            ("sophie", "alex"),
        ):
            Follow.objects.get_or_create(
                follower=users[follower],
                following=users[following],
            )

        created_posts = []
        for username, text in POSTS:
            post, _ = Post.objects.get_or_create(author=users[username], text=text)
            sync_post_hashtags(post)
            created_posts.append(post)

        for user, post, value in (
            (users["alex"], created_posts[1], Reaction.Value.LIKE),
            (users["lina"], created_posts[0], Reaction.Value.LIKE),
            (users["max"], created_posts[0], Reaction.Value.LIKE),
            (users["sophie"], created_posts[2], Reaction.Value.LIKE),
            (users["alex"], created_posts[3], Reaction.Value.LIKE),
        ):
            Reaction.objects.update_or_create(
                user=user,
                post=post,
                defaults={"value": value},
            )

        self.stdout.write(
            self.style.SUCCESS("Демо-данные готовы. Логин: alex, пароль: birdter-demo")
        )
