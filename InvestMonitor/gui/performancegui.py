from argparse import ArgumentError
from typing import List, Callable, Any
import matplotlib
import matplotlib.pyplot as plt
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from base.baseqtderivates import BaseGridLayout, BaseComboBox, BaseWidget, BaseToolBar, BaseLabel
from base.messagebox import ErrorBox
from generictable_stuff.okcanceldialog import OkDialog
from gui.mplcanvas import MplCanvas
from imon.enums import Period, AllowedPeriods
from interface.interfaces import XDepotPerformanceData

matplotlib.use("qtagg")
from PySide6.QtWidgets import QApplication, QHBoxLayout, QFrame, QWidget, QScrollArea, QMainWindow


class PerformanceDialog(OkDialog):
    def __init__(self):
        OkDialog.__init__(self)
        self._performPanel = PerformancePanel()
        self.addWidget(self._performPanel, 0)
        self.setRowStretch(0, 1)

    def setPerformanceData( self, x:XDepotPerformanceData ):
        self._performPanel.setPerformData( x )
        


#############################################################
class PerformancePanel( BaseWidget ):
    """
    Plottet die Kurven, deren Daten in XDepotPerformance enthalten sind.
    Das sind entweder die Investitionen zusammen mit der Entwicklung dieser Investitionen (Wertentwicklung),
    also zwei Kurven. Oder eine Renditekurve, die prozentual die tagesgenaue Rendite ausweist.
    """
    def __init__(self):
        BaseWidget.__init__( self )
        self._title = ""
        self._x:XDepotPerformanceData = None
        self._layout = BaseGridLayout()
        self.setLayout( self._layout )
        self._titleLabel = BaseLabel()
        self._mplCanvas = MplCanvas()
        self._createGui()

    def _createGui( self ):
        l = self._layout
        r, c = 0, 0
        #die Überschrift:
        font = QFont()
        font.setBold(True)
        font.setPointSize(16)
        font.setUnderline(True)
        self._titleLabel.setFont(font)
        l.addWidget(self._titleLabel, r, c, 1, 2, alignment=Qt.AlignmentFlag.AlignCenter)
        r += 1
        #der Graph:
        l.addWidget( self._mplCanvas, r, c, 1, 2 )
        l.setColumnStretch( 0, 0 )

    def setPerformData( self, x:XDepotPerformanceData ):
        self._x = x
        self._titleLabel.setText(x.title)

    def plot( self ):
        plt.tight_layout()
        self._mplCanvas.figure.subplots_adjust( top=0.9 )
        plt.setp( self._mplCanvas.ax1.get_xticklabels(), fontsize=6 )
        plt.setp( self._mplCanvas.ax1.get_yticklabels(), fontsize=6 )

        try:
            # kann schiefgehen im TEST-Betrieb und kann dann ignoriert werden
            days = self._x.tradingDaysASC
            if self._x.invest:
                self._mplCanvas.ax1.plot( days, self._x.invest, color="black", label="Investitionen" )
            if self._x.perform:
                self._mplCanvas.ax1.plot( days, self._x.perform, color="green", label="Performance" )
            if self._x.rendite:
                self._mplCanvas.ax1.plot( days, self._x.rendite, color="red", label="Vh. Invest./Performance" )
            self._mplCanvas.ax1.legend(fontsize=8)
            self._mplCanvas.ax1.grid()
        except Exception as ex:
            print( ex )

##############################################################
class PerformancePanelDuo(BaseWidget):
    """
    Enthält 2 PerformancePanel-Objekte: Links das mit den 2 Kurven für Invest und Performance,
    rechts das mit der Renditekurve
    """
    #def __init__(self, panelLeft:PerformancePanel, panelRight:PerformancePanel):
    def __init__( self, performDataLeft:XDepotPerformanceData, performDataRight:XDepotPerformanceData ):
        BaseWidget.__init__(self)
        self._dataLeft = performDataLeft
        self._dataRight = performDataRight
        self._panelLeft = PerformancePanel()
        self._panelRight = PerformancePanel()
        self._panelLeft.setPerformData(self._dataLeft)
        self._panelRight.setPerformData(self._dataRight)
        self._layout = QHBoxLayout()
        self.setLayout(self._layout)
        self._layout.addWidget(self._panelLeft, alignment=Qt.AlignmentFlag.AlignCenter)
        self._layout.addWidget(self._panelRight, alignment=Qt.AlignmentFlag.AlignCenter)

    def plot( self ):
        self._panelLeft.plot()
        self._panelRight.plot()

    def setPerformData( self, performDataLeft:XDepotPerformanceData, performDataRight:XDepotPerformanceData ):
        self._dataLeft = performDataLeft
        self._dataRight = performDataRight

#############################################################
class AllPanelsContainer( BaseWidget ):
    """
    BaseWidget, das alle PerformancePanels enthält.
    Es wird das zentrale Widget der PerformancePanelsScrollArea
    """
    def __init__( self ):
        BaseWidget.__init__( self )
        self._layout = BaseGridLayout()
        self.setLayout(self._layout)
        self._row = 0
        self._allPanels:List[PerformancePanelDuo] = list()

    def addPerformancePanelDuo( self, performancePanelDuo: PerformancePanelDuo ):
        self._layout.addWidget(performancePanelDuo, self._row, 0)
        self._row += 1
        self._allPanels.append(performancePanelDuo)

    def plot( self ):
        for duo in self._allPanels:
            duo.plot()

##############################################################
class AllPanelsContainerScrollArea( QScrollArea ):
    """
    Scrollt einen AllPanelsContainer
    """
    def __init__(self):
        QScrollArea.__init__( self )
        self._allPanels = AllPanelsContainer()
        self.setWidget( self._allPanels )
        self.setVerticalScrollBarPolicy( Qt.ScrollBarPolicy.ScrollBarAlwaysOn )
        self.setHorizontalScrollBarPolicy( Qt.ScrollBarPolicy.ScrollBarAlwaysOn )
        self.setWidgetResizable( True )

    def setAllPanelsContainer( self, container:AllPanelsContainer ):
        self._allPanels = container
        self.setWidget(self._allPanels)

    def getAllPanelsContainer( self ) -> AllPanelsContainer:
        return self._allPanels

##############################################################
class PeriodComboBox(BaseComboBox):
    period_changed = Signal(Period)

    def __init__(self):
        BaseComboBox.__init__(self)
        self.addItems( AllowedPeriods.periodTexts )
        self.currentIndexChanged.connect(self.onIndexChanged)

    def setCurrent( self, period:Period ):
        try:
            idx = AllowedPeriods.periodEnums.index(period)
            self.setCurrentIndex(idx)
        except:
            box = ErrorBox(title="Programmfehler", msg="PeriodComboBox.setCurrent(): Period " + str(period) + " ist unbekannt.", more="" )
            box.exec()

    def onIndexChanged( self, newindex:int):
        self.period_changed.emit(AllowedPeriods.periodEnums[newindex])

##############################################################
class AllPanelsToolBar(BaseToolBar):
    period_changed = Signal(Period)

    def __init__( self ):
        BaseToolBar.__init__(self)
        self._periodCombo = PeriodComboBox()
        # self._periodCombo.period_changed.connect(self.onComboIndexChanged)
        self._periodCombo.period_changed.connect( lambda newperiod: self.period_changed.emit(newperiod) )
        self.addWidget( BaseLabel( "Performance seit " ) )
        self.addWidget(self._periodCombo)

    def setPeriodCombo( self, period:Period ):
        self._periodCombo.setCurrent(period)

##############################################################
class AllPanelsMainWindow(QMainWindow):
    def __init__( self, period:Period=Period.fiveYears ):
        QMainWindow.__init__(self)
        self._period = period
        self._toolBar = AllPanelsToolBar()
        self._toolBar.setPeriodCombo(period)
        self._scrollArea = AllPanelsContainerScrollArea()
        self.setCentralWidget(self._scrollArea)
        self.addToolBar(self._toolBar)
        self._toolBar.period_changed.connect(self.onPeriodChanged)

    def onPeriodChanged( self, newperiod:Period ):
        print("New period: ", newperiod)

    def getAllPanelsContainer( self ) -> AllPanelsContainer:
        return self._scrollArea.getAllPanelsContainer()

    def setAllPanelsContainer( self, container:AllPanelsContainer ):
        self._scrollArea.setAllPanelsContainer(container)

    def show( self ):
        self._scrollArea.getAllPanelsContainer().plot()
        super().show()

##########  TEST ###  TEST  ###################################################
def testToolBar():
    app = QApplication()
    win = AllPanelsMainWindow()
    win.show()
    app.exec()

def testCombo():
    app = QApplication()
    cbo = PeriodComboBox()
    cbo.setCurrent(period=Period.threYears)
    cbo.show()
    app.exec()

def test():
    app = QApplication()
    xL = XDepotPerformanceData()
    from pandas import DatetimeIndex
    xL.tradingDaysASC = DatetimeIndex(['2021-11-29', '2021-11-30', '2021-12-01', '2021-12-02',
               '2021-12-03', '2021-12-06', '2021-12-07', '2021-12-08',
               '2021-12-09', '2021-12-10'],
              dtype='datetime64[ns]', name='Date', freq=None)
    xL.title = "Wertentwicklung alle WP-Arten"
    xL.invest = [100, 110, 120, 130, 140, 150, 160, 170, 180, 190]
    xL.perform = [90, 98, 100, 140, 160, 175, 190, 200, 210, 220]

    xR = XDepotPerformanceData()
    xR.title = "Rendite aller WP-Arten"
    xR.tradingDaysASC = xL.tradingDaysASC
    xR.rendite = [-2.3, -2.0, -1.8, 2.3, 4.5, 8.9, 3.5, -1.3, 2.4, 6.7]
    # dlg = PerformanceDialog()
    # dlg.setPerformanceData( x )
    # dlg.show()
    panduo = PerformancePanelDuo(xL, xR)
    sh = panduo.sizeHint()
    print("sh panduo: ", sh)
    #panduo.plot()
    #panduo.show()
    allPanelsContainer = AllPanelsContainer()
    allPanelsContainer.addPerformancePanelDuo(panduo)
    #allPanelsContainer.show()
    # scrollArea = AllPanelsContainerScrollArea()
    # scrollArea.setWidget(allPanelsContainer)
    # scrollArea.show()
    win = AllPanelsMainWindow()
    win.setAllPanelsContainer(allPanelsContainer)
    win.show()
    win.resize(sh)
    app.exec()

if __name__ == '__main__':
    test()
    #testToolBar()
    #testCombo()