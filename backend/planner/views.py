from rest_framework.response import Response
from rest_framework.views import APIView

from .clients.geocode import GeocodeError
from .clients.routing import RoutingError
from .clients.weather import WeatherError
from .serializers import TripRequestSerializer
from .trip_planner import plan_trip


class TripPlanView(APIView):
    def post(self, request):
        serializer = TripRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            result = plan_trip(
                origin_address=data["origin"],
                destination_address=data["destination"],
                departure_dt=data["departure_datetime"],
                load_lb=data["load_weight_lb"],
                interval_miles=int(data["checkpoint_interval_miles"]),
            )
        except GeocodeError as exc:
            return Response({"error": "geocode", "detail": str(exc)}, status=422)
        except RoutingError as exc:
            return Response({"error": "routing", "detail": str(exc)}, status=502)
        except WeatherError as exc:
            return Response({"error": "weather", "detail": str(exc)}, status=502)

        return Response(result)


class HealthView(APIView):
    def get(self, request):
        return Response({"status": "ok"})
