from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, JSONParser
from django.db import transaction
from django.db.models import F
from .models import List, Game
from .serializers import ListSerializer, GameSerializer
import csv
import json
import io


class ListViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar listas de rankings.
    Provee operaciones CRUD completas.
    """
    queryset = List.objects.all()
    serializer_class = ListSerializer


class GameViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar juegos con reordenamiento automático de posiciones.
    
    Reglas de negocio:
    - Al insertar en posición ocupada: juegos >= nueva_posicion se desplazan +1
    - Al eliminar: juegos > posicion_eliminada se desplazan -1
    - No existen huecos: posiciones consecutivas desde 1
    """
    serializer_class = GameSerializer

    def get_queryset(self):
        """Permite filtrar juegos por lista"""
        list_id = self.request.query_params.get('list_id')
        qs = Game.objects.all()
        
        if list_id:
            qs = qs.filter(list_id=list_id)
        
        return qs.order_by('list_id', 'position')

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        Crear un juego con reordenamiento automático.
        Si la posición ya está ocupada, desplaza los juegos hacia abajo.
        """
        list_id = request.data.get('list')
        position = request.data.get('position')
        
        try:
            game_list = List.objects.get(id=list_id)
        except List.DoesNotExist:
            return Response(
                {'error': 'La lista especificada no existe'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        if position is None:
            max_position = Game.objects.filter(list_id=list_id).count()
            position = max_position + 1
            request.data['position'] = position
        else:
            position = int(position)
            Game.objects.filter(list_id=list_id, position__gte=position).update(position=F('position') + 1)
        
        return super().create(request, *args, **kwargs)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        """
        Actualizar un juego con reordenamiento si cambia la posición.
        """
        instance = self.get_object()
        old_position = instance.position
        old_list_id = instance.list_id
        new_position = request.data.get('position', old_position)
        new_list_id = request.data.get('list', old_list_id)
        
        new_position = int(new_position)
        
        if old_list_id != new_list_id or old_position != new_position:
            Game.objects.filter(list_id=old_list_id,position__gt=old_position).update(position=F('position') - 1)
            
            Game.objects.filter(list_id=new_list_id,position__gte=new_position).exclude(id=instance.id).update(position=F('position') + 1)
        
        return super().update(request, *args, **kwargs)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        """
        Eliminar un juego y cerrar el hueco desplazando hacia arriba.
        """
        instance = self.get_object()
        list_id = instance.list_id
        position = instance.position
        
        response = super().destroy(request, *args, **kwargs)
        
        Game.objects.filter(
            list_id=list_id,
            position__gt=position
        ).update(position=F('position') - 1)
        
        return response

    @action(detail=False, methods=['post'], parser_classes=[MultiPartParser, JSONParser])
    def bulk_import(self, request):
        """
        Importación masiva de juegos desde CSV o JSON.
        
        Formato CSV esperado:
        name,position,list_id
        Game1,1,1
        Game2,2,1
        
        Formato JSON esperado:
        [
            {"name": "Game1", "position": 1, "list": 1},
            {"name": "Game2", "position": 2, "list": 1}
        ]
        """
        file_obj = request.FILES.get('file')
        data = request.data.get('data')
        
        if not file_obj and not data:
            return Response(
                {'error': 'Debe proporcionar un archivo o datos JSON'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        games_to_create = []
        
        try:
            with transaction.atomic():
                if file_obj and file_obj.name.endswith('.csv'):
                    decoded_file = file_obj.read().decode('utf-8')
                    csv_reader = csv.DictReader(io.StringIO(decoded_file))
                    
                    for row in csv_reader:
                        list_id = int(row['list_id'])
                        position = int(row['position'])
                        
                        Game.objects.filter(
                            list_id=list_id,
                            position__gte=position
                        ).update(position=F('position') + 1)
                        
                        games_to_create.append({
                            'name': row['name'],
                            'position': position,
                            'list': list_id
                        })
                
                elif data:
                    if isinstance(data, str):
                        data = json.loads(data)
                    
                    for item in data:
                        list_id = item['list']
                        position = item['position']
                        
                        Game.objects.filter(
                            list_id=list_id,
                            position__gte=position
                        ).update(position=F('position') + 1)
                        
                        games_to_create.append(item)
                
                created_games = []
                for game_data in games_to_create:
                    serializer = self.get_serializer(data=game_data)
                    serializer.is_valid(raise_exception=True)
                    serializer.save()
                    created_games.append(serializer.data)
                
                return Response(
                    {
                        'message': f'{len(created_games)} juegos importados exitosamente',
                        'games': created_games
                    },
                    status=status.HTTP_201_CREATED
                )
        
        except Exception as e:
            return Response(
                {'error': f'Error al importar: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
