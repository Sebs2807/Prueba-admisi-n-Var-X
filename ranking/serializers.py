from rest_framework import serializers
from .models import List, Game


class GameSerializer(serializers.ModelSerializer):
    class Meta:
        model = Game
        fields = ['id', 'name', 'position', 'list']


class ListSerializer(serializers.ModelSerializer):
    games = GameSerializer(many=True, read_only=True)
    
    class Meta:
        model = List
        fields = ['id', 'name', 'games']
