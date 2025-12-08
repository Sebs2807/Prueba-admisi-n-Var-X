from django.db import models

class List(models.Model):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Game(models.Model):
    name = models.CharField(max_length=100)
    position = models.PositiveIntegerField()
    list = models.ForeignKey(List, related_name='games', on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.position} - {self.name}"
