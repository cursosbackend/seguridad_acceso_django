from django.db import models
from django.contrib.auth.models import User


class Article(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name="articles")
    published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        permissions = [
            ("can_edit_article", "Puede editar artículos"),
            ("can_publish_article", "Puede publicar artículos"),
            ("can_delete_article", "Puede eliminar artículos"),
        ]

    def __str__(self):
        return self.title
