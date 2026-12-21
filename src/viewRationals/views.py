from copy import deepcopy

from PyQt5 import QtWidgets
from madcad import rendering, settings, vec3, fvec3
import numpy as np
import math
from PIL import Image, ImageDraw

from screenView import ScreenView
from renderView import RenderView
from timing import timing


def _normalize_background_color():
    background = settings.display['background_color']
    if not hasattr(background, 'x'):
        settings.display['background_color'] = vec3(*background)


class ViewRender:
    def __init__(self, type: str) -> None:
        self.type = type
        _normalize_background_color()
        self.render_scene = rendering.Scene(options=None)
        self.render_view = RenderView(self.render_scene, share=False)

    # def __del__(self):
    #     del self.render_scene
    #     del self.render_view

    def set_projection(self, projection):
        self.render_view.set_projection(projection)

    def set_navigation(self, navigation):
        self.render_view.set_navigation(navigation)

    def render(self, resx, resy, objs):
        self.render_scene.update(objs)
        if self.type in ['3DVIEW', '3DLEFT', '3DTOP', '3DFRONT']:
            self.render_view.resize((resx // 2, resy // 2))
        else:
            self.render_view.resize((resx, resy))
        img = self.render_view.render()
        # render_view uses enable_alpha, so pixels not covered by geometry have alpha 0
        bg_color = settings.display['background_color']
        background = Image.new('RGBA', img.size, (*(round(c * 255) for c in bg_color), 255))
        background.alpha_composite(img)
        del img
        return background
    
    def rotate3DVideo(self, dx):
        if self.type in ['3D', '3DVIEW']:
            self.render_view.navigation.yaw += dx*math.pi

    def rotateTo3DVideo(self, dx):
        if self.type in ['3D', '3DVIEW']:
            self.render_view.navigation.yaw = dx*math.pi

    def moveTo(self, x, y=0., z=0.):
        self.render_view.navigation.center.x = x
        if self.type != '2D':
            self.render_view.navigation.center.y = y
            self.render_view.navigation.center.z = z
        else:
            self.render_view.navigation.center.z = y
            self.render_view.navigation.center.y = z


class View(QtWidgets.QWidget):
    def __init__(self, type: str, mainWindow, parent=None) -> None:
        super().__init__()
        _normalize_background_color()
        self.type = type
        self.active = False
        self.render_scene = None
        self.render_view = None
        self.scene = rendering.Scene(options=None)
        self.scr_view:ScreenView = ScreenView(mainWindow, self.scene, parent=parent)
        self.set_projection()
        self.set_navigation()
        self.layout = QtWidgets.QHBoxLayout()
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.addWidget(self.scr_view)
        self.setLayout(self.layout)
        self.setContentsMargins(0, 0, 0, 0)

    def set_projection(self):
        if self.type in ['3D', '3DVIEW']:
            self.scr_view.projection = rendering.Perspective(fov=np.deg2rad(30))
        else:
            self.scr_view.projection = rendering.Orthographic()

    def set_navigation(self):
        if 'LEFT' in self.type:
            self.scr_view.navigation = rendering.Turntable(yaw=np.deg2rad(90), pitch=0)
        elif 'TOP' in self.type:
            self.scr_view.navigation = rendering.Turntable(yaw=0, pitch=np.deg2rad(90))
        else:
            self.scr_view.navigation = rendering.Turntable(yaw=0, pitch=0)

    def adjust_view(self):
        box = self.scr_view.scene.root.box
        if box.isempty():
            return
        self.scr_view.navigation.center(box.center)
        self.scr_view.adjust(box)

    def set_active(self, active: bool):
        self.active = active

    def load_objs(self, objs):
        self.scene.update(objs)
        self.scene.prepare()
        self.scr_view.update()
        self.scr_view.show()
        self.scr_view.repaint()

    def initialize(self, objs):
        self.load_objs(objs)
        self.adjust_view()
        self.scr_view.update()
        self.update()

    def reinit(self, objs):
        self.load_objs(objs)
        if self.type not in ['3D', '3DVIEW']:
            self.adjust_view()
        self.scr_view.update()
        self.update()

    def reset(self, objs):
        self.load_objs(objs)
        self.scr_view.update()
        self.update()

    def center(self):
        self.set_projection()
        self.set_navigation()
        self.adjust_view()
        self.scr_view.update()
        self.update()

    def clear(self):
        self.set_projection()
        self.set_navigation()
        self.scr_view.scene.update({})
        self.scr_view.scene.prepare()
        self.adjust_view()
        self.scr_view.update()
        self.update()

    def switch_display_id(self, id, state=None):
        if len(self.scr_view.scene.item([0])) == 1:
            disp = self.scr_view.scene.item([0])[0].displays[id]
        else:
            disp = self.scr_view.scene.item([0])[id]
        if type(disp).__name__ in ('SolidDisplay', 'WebDisplay'):
            if self.type == '2D':
                disp.vertices.selectsub(1)
            else:
                disp.vertices.selectsub(0)
            disp.selected = state if state is not None else not any(disp.vertices.flags & 0x1)
        else:
            disp.selected = state if state is not None else not disp.selected
        self.scr_view.update()

    @timing
    def render(self, resx, resy, objs):
        if not self.render_view:
            self.render_scene = rendering.Scene(options=None)
            self.render_view = RenderView(self.render_scene)
        projection = deepcopy(self.scr_view.projection)
        navigation = deepcopy(self.scr_view.navigation)
        self.render_view.projection = projection
        self.render_view.navigation = navigation
        self.render_scene.update(objs)
        self.render_scene.prepare()

        if self.type in ['3DVIEW', '3DLEFT', '3DTOP', '3DFRONT']:
            self.render_view.resize((resx // 2, resy // 2))
        else:
            self.render_view.resize((resx, resy))
        img = self.render_view.render()
        del projection
        del navigation
        return img
    
    def rotate3DView(self, dx):
        if self.type in ['3D', '3DVIEW']:
            self.scr_view.navigation.yaw += dx*math.pi
            self.scr_view.update()
            self.update()

    def rotate3DVideo(self, dx):
        if self.type in ['3D', '3DVIEW']:
            self.scr_view.navigation.yaw += dx*math.pi

    def moveTo(self, x, y=0., z=0.):
        if self.scr_view and self.scr_view.navigation:
            if self.type != '2D':
                center = fvec3(x, y, z)
            else:
                center = fvec3(x, z, y)
            self.scr_view.navigation.center(center)
            self.scr_view.update()
            self.update()


class Views(QtWidgets.QWidget):
    def __init__(self, mainWindow, parent=None) -> None:
        super().__init__(parent=parent)
        self.mode = ''
        self.mode_3d = '3D'
        self.views = {}
        self.mainWindow = mainWindow
        self.navigation = None
        self.projection = None
        self.main_layout = None
        self.parent = parent
        self.init_views()
        self.set_mode(self.mode_3d)

    def init_views(self):
        self.views = {}
        self.views['1D'] = View('1D', self.mainWindow, parent=self.parent)
        self.views['2D'] = View('2D', self.mainWindow, parent=self.parent)
        self.views['3D'] = View('3D', self.mainWindow, parent=self.parent)
        names = ['3DFRONT', '3DTOP', '3DLEFT', '3DVIEW']
        for name in names:
            self.views[name] = View(name, self.mainWindow, parent=self.parent)

    def set_mode(self, mode: str):
        if self.layout():
            for i in reversed(range(self.layout().count())):
                if self.mode == '3DSPLIT':
                    layout = self.layout().itemAt(i).layout()
                    for j in reversed(range(layout.count())):
                        layout.itemAt(j).widget().setParent(None)
                    layout.setParent(None)
                else:
                    self.layout().itemAt(i).widget().setParent(None)
        else:
            self.main_layout = QtWidgets.QVBoxLayout(self)
            self.setLayout(self.main_layout)

        if mode == '3D':
            self.navigation = deepcopy(self.views['3DVIEW'].scr_view.navigation)
            self.projection = deepcopy(self.views['3DVIEW'].scr_view.projection)
        elif mode == '3DSPLIT':
            self.navigation = deepcopy(self.views['3D'].scr_view.navigation)
            self.projection = deepcopy(self.views['3D'].scr_view.projection)
        else:
            self.navigation = None

        for view in self.views.values():
            view.set_active(False)
        
        if mode == '1D':
            self.views['1D'] = View('1D', self.mainWindow, parent=self.parent)
            self.views['1D'].set_active(True)
            self.main_layout.addWidget(self.views['1D'])
        elif mode == '2D':
            self.views['2D'] = View('2D', self.mainWindow, parent=self.parent)
            self.views['2D'].set_active(True)
            self.main_layout.addWidget(self.views['2D'])
        elif mode == '3D':
            self.views['3D'] = View('3D', self.mainWindow, parent=self.parent)
            if self.navigation:
                self.views['3D'].scr_view.navigation = self.navigation
                self.views['3D'].scr_view.projection = self.projection
            self.views['3D'].set_active(True)
            self.main_layout.addWidget(self.views['3D'])
            self.mode_3d = '3D'
        else:
            names = ['3DFRONT', '3DTOP', '3DLEFT', '3DVIEW']
            for name in names:
                self.views[name] = View(name, self.mainWindow, parent=self.parent)
                self.views[name].set_active(True)
                if self.navigation and name == '3DVIEW':
                    self.views['3DVIEW'].scr_view.navigation = self.navigation
                    self.views['3DVIEW'].scr_view.projection = self.projection
            self.up_layout = QtWidgets.QHBoxLayout()
            self.down_layout = QtWidgets.QHBoxLayout()
            self.up_layout.addWidget(self.views['3DTOP'])
            self.up_layout.addWidget(self.views['3DFRONT'])
            self.down_layout.addWidget(self.views['3DLEFT'])
            self.down_layout.addWidget(self.views['3DVIEW'])
            self.up_layout.setContentsMargins(0, 0, 0, 0)
            self.down_layout.setContentsMargins(0, 0, 0, 0)
            self.main_layout.addLayout(self.up_layout)
            self.main_layout.addLayout(self.down_layout)
            self.mode_3d = '3DSPLIT'
        
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.mode = mode
        self.update()

    def get_mode(self):
        return self.mode
    
    def get_mode_3d(self):
        return self.mode_3d

    def initialize(self, objs):
        view: View
        for view in self.views.values():
            if view.active:
                view.initialize(objs)

    def reinit(self, objs):
        view: View
        for view in self.views.values():
            if view.active:
                view.reinit(objs)

    @timing
    def reset(self, objs):
        view: View
        for view in self.views.values():
            if view.active:
                view.reset(objs)

    def center(self):
        view: View
        for view in self.views.values():
            if view.active:
                view.center()

    def clear(self):
        view: View
        for view in self.views.values():
            if view.active:
                view.clear()

    def rotate3DView(self, dx):
        if self.mode in ['3D', '3DSPLIT']:
            if self.mode == '3D':
                name = '3D'
            else:
                name = '3DVIEW'
            self.views[name].rotate3DView(dx)
            self.update()

    def rotate3DVideo(self, dx):
        if self.mode in ['3D', '3DSPLIT']:
            if self.mode == '3D':
                name = '3D'
            else:
                name = '3DVIEW'
            self.views[name].rotate3DVideo(dx)

    def moveTo(self, x, y=0, z=0):
        if self.mode == '3DSPLIT':
            for view in self.views.values():
                view.moveTo(x, y, z)
        else:
            self.views[self.mode].moveTo(x, y, z)

    def switch_display_id(self, id, state=None):
        view: View
        for view in self.views.values():
            if view.active:
                view.switch_display_id(id, state=state)

    def render(self, resx, resy, objs):
        if self.mode != '3DSPLIT':
            img = self.views[self.mode].render(resx, resy, objs)
            return img

        background = Image.new('RGBA', (resx, resy), (180, 180, 180, 255))
        draw = ImageDraw.Draw(background)
        img_top = self.views['3DTOP'].render(resx, resy, objs)
        img_front = self.views['3DFRONT'].render(resx, resy, objs)
        img_left = self.views['3DLEFT'].render(resx, resy, objs)
        img_view = self.views['3DVIEW'].render(resx, resy, objs)
        background.alpha_composite(img_top,   dest=(0, 0))
        background.alpha_composite(img_front, dest=(resx // 2, 0))
        background.alpha_composite(img_left,  dest=(0, resy // 2))
        background.alpha_composite(img_view,  dest=(resx // 2, resy // 2))
        draw.line((resx // 2, 0, resx // 2, resy), (180, 180, 180, 255), width=4)
        draw.line((0, resy // 2, resx, resy // 2), (180, 180, 180, 255), width=4)
        del draw
        del img_top
        del img_front
        del img_left
        del img_view
        return background
