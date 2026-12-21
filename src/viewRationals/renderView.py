from copy import deepcopy

import numpy as np
from PIL import Image
from madcad import rendering, uvec2


class RenderView(rendering.Offscreen3D):
    def __init__(self, scene, size=uvec2(1920, 1080), navigation=None, projection=None, share=True, ctx=None):
        self.navigation = navigation if navigation is not None else rendering.Turntable()
        self.projection = projection if projection is not None else rendering.Orthographic()
        self._size = tuple(size)
        super().__init__(scene, size=self._size, enable_alpha=True)

    def set_projection(self, projection):
        self.projection = deepcopy(projection)

    def set_navigation(self, navigation):
        self.navigation = deepcopy(navigation)

    def resize(self, size):
        self._size = tuple(size)

    def render(self):
        width, height = self._size
        self.scene.prepare()
        view = self.navigation.matrix() if self.navigation else None
        projection = None
        if self.projection and self.navigation:
            projection = self.projection.matrix(width / height, self.navigation.distance)
        super().render(size=self._size, view=view, proj=projection)
        return Image.fromarray(np.asarray(self.color), mode='RGBA')