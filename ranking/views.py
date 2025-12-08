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
    queryset = List.objects.all()
    serializer_class = ListSerializer


class GameViewSet(viewsets.ModelViewSet):
    serializer_class = GameSerializer

    def get_queryset(self):
        list_id = self.request.query_params.get("list_id")
        qs = Game.objects.all()
        if list_id:
            qs = qs.filter(list_id=list_id)
        return qs.order_by("list_id", "position")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        """
        Crea un juego nuevo

        Si no se especifica la posición, se añade al final de la lista.
        Se la posición ya está ocupada, se desplazan los juegos existentes.
        Si la posición es mayor que el total de juegos + 1, se añade al final.
        Si la lista no existe, se devuelve un error 404.
        """
        mutable_data = request.data.copy()

        list_id = int(mutable_data.get("list"))
        position = mutable_data.get("position")

        # Lista debe existir
        if not List.objects.filter(id=list_id).exists():
            return Response({"error": "La lista especificada no existe"}, status=404)

        total_items = Game.objects.filter(list_id=list_id).count()

        # Posición no especificada
        if position is None:
            position = total_items + 1
        else:
            position = int(position)

            # Ajustar posición si es mayor que total_items + 1
            if position > total_items + 1:
                position = total_items + 1

            # Mover todos los juegos a partir de la posición dada si la posición ya está ocupada
            if position <= total_items:
                Game.objects.filter(list_id=list_id, position__gte=position).update(
                    position=F("position") + 1
                )

        mutable_data["position"] = position

        serializer = self.get_serializer(data=mutable_data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data, status=201)

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        """
        Actualiza un juego existente

        Permite cambiar la posición y/o la lista del juego.
        """
        instance = self.get_object()
        mutable_data = request.data.copy()

        old_position = instance.position
        old_list = instance.list_id

        new_position = int(mutable_data.get("position", old_position))
        new_list = int(mutable_data.get("list", old_list))

        if new_list == old_list and new_position == old_position:
            return super().update(request, *args, **kwargs)

        total_items_new_list = Game.objects.filter(list_id=new_list).count()

        if new_position > total_items_new_list:
            new_position = total_items_new_list

        mutable_data["position"] = new_position

        Game.objects.filter(list_id=old_list, position__gt=old_position).update(
            position=F("position") - 1
        )

        Game.objects.filter(list_id=new_list, position__gte=new_position).exclude(
            id=instance.id
        ).update(position=F("position") + 1)

        serializer = self.get_serializer(instance, data=mutable_data)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

    @transaction.atomic
    def destroy(self, request, *args, **kwargs):
        """
        Elimina un juego existente

        Ajusta las posiciones de los juegos restantes en la lista.
        """
        instance = self.get_object()
        list_id = instance.list_id
        position = instance.position

        response = super().destroy(request, *args, **kwargs)

        Game.objects.filter(list_id=list_id, position__gt=position).update(
            position=F("position") - 1
        )

        return response

    @action(
        detail=False, methods=["post"], parser_classes=[MultiPartParser, JSONParser]
    )
    def bulk_import(self, request):
        """
        Importa múltiples juegos desde un archivo CSV o JSON

        El archivo CSV debe tener las columnas: name, list_id, position
        El JSON debe ser una lista de objetos con los campos: name, list, position
        """

        file_obj = request.FILES.get("file")
        raw_data = request.data.get("data")

        if not file_obj and not raw_data:
            return Response({"error": "Debe proporcionar archivo o JSON"}, status=400)

        items = []

        if file_obj and file_obj.name.endswith(".csv"):
            decoded = file_obj.read().decode("utf-8")
            reader = csv.DictReader(io.StringIO(decoded))
            for row in reader:
                items.append(
                    {
                        "name": row["name"],
                        "list": int(row["list_id"]),
                        "position": int(row["position"]),
                    }
                )

        if raw_data:
            if isinstance(raw_data, str):
                raw_data = json.loads(raw_data)
            for item in raw_data:
                items.append(
                    {
                        "name": item["name"],
                        "list": int(item["list"]),
                        "position": int(item["position"]),
                    }
                )

        items.sort(key=lambda x: (x["list"], x["position"]))

        created_games = []
        position_cache = {}

        try:
            with transaction.atomic():

                for item in items:
                    list_id = item["list"]
                    position = item["position"]

                    if not List.objects.filter(id=list_id).exists():
                        raise Exception(f"La lista {list_id} no existe.")

                    if list_id not in position_cache:
                        position_cache[list_id] = Game.objects.filter(
                            list_id=list_id
                        ).count()

                    total_items = position_cache[list_id]

                    if position > total_items + 1:
                        position = total_items + 1

                    if position <= total_items:
                        Game.objects.filter(
                            list_id=list_id, position__gte=position
                        ).update(position=F("position") + 1)
                        total_items += 1
                    else:
                        total_items += 1

                    position_cache[list_id] = total_items
                    item["position"] = position

                    serializer = self.get_serializer(data=item)
                    serializer.is_valid(raise_exception=True)
                    serializer.save()

                    created_games.append(serializer.data)

                return Response(
                    {
                        "message": f"{len(created_games)} juegos importados exitosamente",
                        "games": created_games,
                    },
                    status=201,
                )

        except Exception as e:
            return Response({"error": str(e)}, status=400)
