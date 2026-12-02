from gui.performancegui import AllPanelsMainWindow, PerformancePanelDuo, AllPanelsContainer
from imon.enums import Period, Performance
from interface.interfaces import XDepotPerformanceData
from logic.depotperformancelogic import DepotPerformanceLogic

class DepotPerformanceController:
    def __init__(self):
        self._logic = DepotPerformanceLogic()
        self._allPanelsWindow = AllPanelsMainWindow()

    def showDepotPerformance( self ):
        xperformdataLeft, xperformdataRight = self._logic.getDepotPerformanceData( period=Period.fiveYears,
                                                                                   wp_art=Performance.wp_all )
        panduo = PerformancePanelDuo(xperformdataLeft, xperformdataRight)
        sh = panduo.sizeHint()
        allPanelsContainer = AllPanelsContainer()
        allPanelsContainer.addPerformancePanelDuo( panduo )
        self._allPanelsWindow.setAllPanelsContainer(allPanelsContainer)
        self._allPanelsWindow.show()
        self._allPanelsWindow.resize(sh)

    # def _createPerformancePanelDuo( self, dataL:XDepotPerformanceData, dataR:XDepotPerformanceData ):
    #     panduo = PerformancePanelDuo( dataL, dataR )
    #     sh = panduo.sizeHint()

