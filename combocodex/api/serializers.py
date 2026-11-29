from rest_framework.serializers import ModelSerializer
from rest_framework import serializers
from main.models import Combo, Legend, Weapon, Guest
from user.models import User
import time

class CachedRepresentationMixin:
    def to_representation(self, instance):
        cache = self.context.setdefault('representation_cache', {})
        key = (type(self), instance.pk)

        if key not in cache:
            cache[key] = super().to_representation(instance)

        return cache[key]

class UserSerializer(CachedRepresentationMixin, ModelSerializer):
    class Meta:
        model = User
        fields = ['username']


class LegendSerializer(CachedRepresentationMixin, ModelSerializer):
    class Meta:
        model = Legend
        fields = ['name', 'id', 'icon']


class WeaponSerializer(ModelSerializer):
    class Meta:
        model = Weapon
        fields = ['name', 'id', 'icon']


class GuestSerializer(ModelSerializer):
    class Meta:
        model = Guest
        fields = ['username']


class ComboSerializer(ModelSerializer):
    url = serializers.CharField(source='get_absolute_url')
    users = UserSerializer(many=True, read_only=True)
    guests = GuestSerializer(many=True, read_only=True)
    legend_one = LegendSerializer()
    weapon_one = WeaponSerializer()
    legend_two = LegendSerializer()
    weapon_two = WeaponSerializer()
    class Meta:
        model = Combo
        fields = ['id', 'url', 'legend_one', 'weapon_one', 'legend_two', 'weapon_two', 'views', 'video', 'created_on', 'users', 'guests']
