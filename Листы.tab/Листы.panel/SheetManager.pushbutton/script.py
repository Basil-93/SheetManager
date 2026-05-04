# -*- coding: utf-8 -*-
#
# SheetManager for pyRevit
# Copyright (C) 2026 Alyabev Vasiliy
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, version 3 of the License.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY.
#
# Repository: https://github.com/ТВОЙ_ЛОГИН/SheetManager
# Telegram: https://t.me/Basil_93
# Channel: https://t.me/BasilARCH

__title__ = "Менеджер\nлистов"
__author__ = "Alyabev Vasiliy"

import clr
import re
import json
import System

clr.AddReference("PresentationCore")
clr.AddReference("PresentationFramework")
clr.AddReference("WindowsBase")
clr.AddReference("System.Xml")
clr.AddReference("System")

from System.IO import StringReader
from System.Xml import XmlReader
from System.Windows.Markup import XamlReader
from System.Windows import MessageBox, MessageBoxButton, MessageBoxImage, MessageBoxResult
from System.Windows import Thickness, VerticalAlignment, GridLength
from System.Windows.Controls import (
    CheckBox,
    Expander,
    StackPanel,
    TextBlock,
    DockPanel,
    Dock,
    ComboBox,
    TextBox,
    Button,
    Grid,
    ColumnDefinition
)
from System.Diagnostics import ProcessStartInfo

from pyrevit import revit, DB, script, forms

doc = revit.doc
uidoc = revit.uidoc
cfg = script.get_config()

VIEW_TEXT_SOURCES = [
    u"Заголовок на листе",
    u"Номер вида",
    u"Имя вида"
]

VIEW_TEXT_FORMATS = [
    u"Как есть",
    u"X-X"
]

SCHEDULE_TEXT_SOURCES = [
    u"Имя вида",
    u"Заголовок таблицы"
]

FIXED_VIEWPORT_ORDER = [
    u"00_План (имя вида)",
    u"03_Разрез (номер вида х2)",
    u"02_Узел/лист"
]


XAML = u"""
<Window
    xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
    Title="Менеджер листов"
    Height="980"
    Width="1500"
    MinHeight="720"
    MinWidth="1220"
    WindowStartupLocation="CenterScreen"
    ResizeMode="CanResize">

    <Grid Margin="10">
        <Grid.ColumnDefinitions>
            <ColumnDefinition Width="720" />
            <ColumnDefinition Width="740" />
        </Grid.ColumnDefinitions>

        <GroupBox Header="Листы" Grid.Column="0" Margin="0,0,10,0">
            <Grid Margin="8">
                <Grid.RowDefinitions>
                    <RowDefinition Height="Auto"/>
                    <RowDefinition Height="Auto"/>
                    <RowDefinition Height="*"/>
                    <RowDefinition Height="Auto"/>
                </Grid.RowDefinitions>

                <TextBox x:Name="tbSearch" Height="26" Margin="0,0,0,8" />

                <StackPanel Orientation="Horizontal" Grid.Row="1" Margin="0,0,0,8">
                    <Button x:Name="btnSelectAll" Content="Выбрать все" Width="110" Height="28" Margin="0,0,8,0"/>
                    <Button x:Name="btnClearAll" Content="Снять выбор" Width="110" Height="28" Margin="0,0,8,0"/>
                    <Button x:Name="btnFromSelection" Content="Взять выделенные в Revit" Width="180" Height="28"/>
                </StackPanel>

                <Border Grid.Row="2" BorderBrush="#CFCFCF" BorderThickness="1">
                    <ScrollViewer VerticalScrollBarVisibility="Auto" HorizontalScrollBarVisibility="Disabled">
                        <StackPanel x:Name="sheetPanel" Margin="6"/>
                    </ScrollViewer>
                </Border>

                <TextBlock x:Name="tbCount"
                           Grid.Row="3"
                           Margin="0,8,0,0"
                           Text="Количество выбранных листов: 0"/>
            </Grid>
        </GroupBox>

        <ScrollViewer Grid.Column="1" VerticalScrollBarVisibility="Auto">
            <StackPanel>

                <GroupBox Header="Параметры нумерации" Margin="0,0,0,10">
                    <StackPanel Margin="10">
                        <TextBlock Text="Начальный номер"/>
                        <TextBox x:Name="tbStartNumber" Height="26" Text="1" Margin="0,4,0,12"/>

                        <TextBlock Text="Префикс"/>
                        <TextBox x:Name="tbPrefix" Height="26" Margin="0,4,0,0"/>
                    </StackPanel>
                </GroupBox>

                <StackPanel Orientation="Horizontal" HorizontalAlignment="Right" Margin="0,0,0,10">
                    <Button x:Name="btnRun" Content="Нумеровать" Width="120" Height="32" Margin="0,0,8,0"/>
                    <Button x:Name="btnClose" Content="Закрыть" Width="100" Height="32"/>
                </StackPanel>

                <GroupBox Header="Переименование листов">
                    <StackPanel Margin="10">

                        <Grid Margin="0,0,0,6">
                            <Grid.ColumnDefinitions>
                                <ColumnDefinition Width="210"/>
                                <ColumnDefinition Width="120"/>
                                <ColumnDefinition Width="90"/>
                                <ColumnDefinition Width="110"/>
                            </Grid.ColumnDefinitions>
                            <TextBlock Grid.Column="0" Text="Видовые экраны" FontWeight="Bold" />
                            <TextBlock Grid.Column="1" Text="Источник" FontWeight="Bold" Margin="8,0,0,0"/>
                            <TextBlock Grid.Column="2" Text="Формат" FontWeight="Bold" Margin="8,0,0,0"/>
                            <TextBlock Grid.Column="3" Text="Префикс" FontWeight="Bold" Margin="8,0,0,0"/>
                        </Grid>

                        <StackPanel x:Name="viewportRulesPanel" Margin="0,0,0,6"/>
                        <Button x:Name="btnAddViewportRule"
                                Content="Добавить правило для вида"
                                Width="180"
                                Height="28"
                                HorizontalAlignment="Left"
                                Margin="0,0,0,14"/>

                        <Grid Margin="0,0,0,6">
                            <Grid.ColumnDefinitions>
                                <ColumnDefinition Width="210"/>
                                <ColumnDefinition Width="120"/>
                                <ColumnDefinition Width="110"/>
                            </Grid.ColumnDefinitions>
                            <TextBlock Grid.Column="0" Text="Спецификации" FontWeight="Bold" />
                            <TextBlock Grid.Column="1" Text="Источник" FontWeight="Bold" Margin="8,0,0,0"/>
                            <TextBlock Grid.Column="2" Text="Префикс" FontWeight="Bold" Margin="8,0,0,0"/>
                        </Grid>

                        <StackPanel x:Name="scheduleRulesPanel" Margin="0,0,0,6"/>
                        <Button x:Name="btnAddScheduleRule"
                                Content="Добавить правило для спецификации"
                                Width="220"
                                Height="28"
                                HorizontalAlignment="Left"
                                Margin="0,0,0,12"/>

                        <StackPanel Orientation="Horizontal" HorizontalAlignment="Right">
                            <Button x:Name="btnClearSheetName"
                                    Content="Очистить имя"
                                    Width="120"
                                    Height="32"
                                    Margin="0,0,8,0"/>
                            <Button x:Name="btnRename"
                                    Content="Переименовать"
                                    Width="140"
                                    Height="32"/>
                        </StackPanel>
                    </StackPanel>
                </GroupBox>

                <GroupBox Header="О разработчике" Margin="0,10,0,0">
                    <StackPanel Margin="10">

                        <TextBlock Text="Автор плагина"
                                   FontWeight="Bold"
                                   Margin="0,0,0,4"/>

                        <TextBlock Text="Алябьев Василий"
                                   Margin="0,0,0,10"/>

                        <TextBlock Text="Предоставляю услуги:"
                                   FontWeight="Bold"
                                   Margin="0,0,0,4"/>

                        <TextBlock Text="• Проектирование ИЖС&#x0a;• Проектная документация для разрешения на строительство коммерческих зданий&#x0a;• 3D визуализация&#x0a;• Создание плагинов для Revit"
                                   TextWrapping="Wrap"
                                   Margin="0,0,0,10"/>

                        <TextBlock Text="Связаться со мной:"
                                   FontWeight="Bold"
                                   Margin="0,0,0,4"/>

                        <TextBlock Margin="0,0,0,4">
                            <Run Text="Telegram: "/>
                            <Hyperlink x:Name="hlTelegram">@Basil_93</Hyperlink>
                        </TextBlock>

                        <TextBlock Text="Email:"
                                   FontWeight="Bold"
                                   Margin="0,0,0,2"/>

                        <TextBox Text="alaybev@yandex.ru"
                                 IsReadOnly="True"
                                 TextWrapping="Wrap"
                                 AcceptsReturn="True"
                                 BorderThickness="0"
                                 Background="Transparent"
                                 Padding="0"
                                 Margin="0,0,0,10"/>

                        <TextBlock Text="Мой Telegram канал:"
                                   FontWeight="Bold"
                                   Margin="0,0,0,4"/>

                        <TextBlock>
                            <Hyperlink x:Name="hlChannel">https://t.me/BasilARCH</Hyperlink>
                        </TextBlock>

                    </StackPanel>
                </GroupBox>

            </StackPanel>
        </ScrollViewer>
    </Grid>
</Window>
"""

REPORT_XAML = u"""
<Window
    xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
    Title="Отчёт"
    Height="650"
    Width="900"
    MinHeight="450"
    MinWidth="650"
    WindowStartupLocation="CenterScreen"
    ResizeMode="CanResize">
    <Grid Margin="10">
        <Grid.RowDefinitions>
            <RowDefinition Height="*"/>
            <RowDefinition Height="Auto"/>
        </Grid.RowDefinitions>

        <TextBox x:Name="tbReport"
                 Grid.Row="0"
                 IsReadOnly="True"
                 VerticalScrollBarVisibility="Auto"
                 HorizontalScrollBarVisibility="Auto"
                 TextWrapping="Wrap"
                 AcceptsReturn="True"
                 AcceptsTab="True"/>

        <StackPanel Grid.Row="1" Orientation="Horizontal" HorizontalAlignment="Right" Margin="0,10,0,0">
            <Button x:Name="btnOk" Content="OK" Width="100" Height="30"/>
        </StackPanel>
    </Grid>
</Window>
"""


def natural_sort_key(text):
    if not text:
        return []
    parts = re.split(r'(\d+)', text)
    result = []
    for part in parts:
        if part.isdigit():
            result.append(int(part))
        else:
            result.append(part.lower())
    return result


def get_builtin_param_string(element, bip):
    try:
        p = element.get_Parameter(bip)
        if p:
            v = p.AsString()
            if v:
                return v
            v = p.AsValueString()
            if v:
                return v
    except:
        pass
    return u""


def get_element_name(element):
    if not element:
        return u""

    for bip in [
        DB.BuiltInParameter.SYMBOL_NAME_PARAM,
        DB.BuiltInParameter.ALL_MODEL_TYPE_NAME,
        DB.BuiltInParameter.VIEW_NAME,
    ]:
        val = get_builtin_param_string(element, bip)
        if val:
            return val

    try:
        name = element.Name
        if name:
            return name
    except:
        pass

    return u""


def get_parameter_as_string(element, param_name):
    if not element:
        return u""
    param = element.LookupParameter(param_name)
    if not param:
        return u""
    try:
        value = param.AsString()
        if value is not None:
            return value
    except:
        pass
    try:
        value = param.AsValueString()
        if value is not None:
            return value
    except:
        pass
    return u""


def add_prefix(prefix, text):
    prefix = (prefix or u"").strip()
    text = (text or u"").strip()
    if prefix and text:
        return u"{} {}".format(prefix, text)
    if prefix:
        return prefix
    return text


def apply_text_format(text, format_name):
    text = (text or u"").strip()
    if not text:
        return u""

    if format_name == u"X-X":
        if u"-" in text:
            return text
        return u"{}-{}".format(text, text)

    return text


def cleanup_schedule_text(text):
    text = (text or u"").strip()
    if text.endswith(u", кг"):
        return text[:-4].strip()
    return text


def schedule_priority_key(text):
    text = (text or u"").strip().lower()
    if text.startswith(u"спецификация элементов"):
        return (0, natural_sort_key(text))
    if text.startswith(u"ведомость деталей"):
        return (1, natural_sort_key(text))
    if text.startswith(u"ведомость расхода стали"):
        return (2, natural_sort_key(text))
    return (3, natural_sort_key(text))


def build_sheet_title(parts):
    cleaned = []
    for p in parts:
        p = (p or u"").strip()
        if p:
            cleaned.append(u"{}.".format(p))
    return u" ".join(cleaned)


def get_sheet_section(sheet):
    sec = get_parameter_as_string(sheet, u"Раздел проекта").strip()
    return sec if sec else u"(Без раздела)"


def get_all_sheets():
    sheets = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.ViewSheet)
        .ToElements()
    )
    sheets = [s for s in sheets if not s.IsPlaceholder]
    sheets.sort(key=lambda s: natural_sort_key(s.SheetNumber))
    return sheets


def get_selected_sheet_ids():
    result = set()
    for eid in uidoc.Selection.GetElementIds():
        el = doc.GetElement(eid)
        if isinstance(el, DB.ViewSheet):
            result.add(el.Id.IntegerValue)
    return result


def find_sheet_by_number(sheet_number):
    sheets = (
        DB.FilteredElementCollector(doc)
        .OfClass(DB.ViewSheet)
        .ToElements()
    )
    for sheet in sheets:
        if sheet.IsPlaceholder:
            continue
        if sheet.SheetNumber == sheet_number:
            return sheet
    return None


def renumber_sheets_strict(selected_sheets, start_number, prefix):
    if not selected_sheets:
        raise Exception(u"Не выбраны листы.")

    current_number = start_number

    with revit.Transaction(u"Нумерация листов"):
        for sheet in selected_sheets:
            new_number = u"{}{}".format(prefix, current_number)

            existing_sheet = find_sheet_by_number(new_number)
            if existing_sheet and existing_sheet.Id != sheet.Id:
                raise Exception(
                    u'Номер "{}" занят листом "{}"'.format(
                        new_number,
                        existing_sheet.Name
                    )
                )

            sheet.SheetNumber = new_number
            current_number += 1


def get_viewport_type_names():
    result = set()
    try:
        viewports = DB.FilteredElementCollector(doc).OfClass(DB.Viewport).ToElements()
        for vp in viewports:
            try:
                t = doc.GetElement(vp.GetTypeId())
                name = get_element_name(t)
                if name:
                    result.add(name)
            except:
                pass
    except:
        pass
    return sorted(list(result), key=natural_sort_key)


def get_schedule_type_names():
    result = set()
    try:
        instances = DB.FilteredElementCollector(doc).OfClass(DB.ScheduleSheetInstance).ToElements()
        for inst in instances:
            try:
                if inst.IsTitleblockRevisionSchedule:
                    continue
            except:
                pass

            try:
                t = doc.GetElement(inst.GetTypeId())
                name = get_element_name(t)
                if name:
                    result.add(name)
            except:
                pass

            try:
                sched_view = doc.GetElement(inst.ScheduleId)
                if sched_view:
                    t2 = doc.GetElement(sched_view.GetTypeId())
                    name2 = get_element_name(t2)
                    if name2:
                        result.add(name2)
            except:
                pass
    except:
        pass
    return sorted(list(result), key=natural_sort_key)


def get_viewport_type_name(viewport):
    try:
        t = doc.GetElement(viewport.GetTypeId())
        name = get_element_name(t)
        if name:
            return name
    except:
        pass
    return u""


def get_schedule_instance_type_name(schedule_instance):
    try:
        t = doc.GetElement(schedule_instance.GetTypeId())
        name = get_element_name(t)
        if name:
            return name
    except:
        pass

    try:
        sched_view = doc.GetElement(schedule_instance.ScheduleId)
        if sched_view:
            t2 = doc.GetElement(sched_view.GetTypeId())
            name2 = get_element_name(t2)
            if name2:
                return name2
    except:
        pass

    return u""


def get_sheet_viewports(sheet):
    result = []
    try:
        vp_ids = sheet.GetAllViewports()
        for vp_id in vp_ids:
            vp = doc.GetElement(vp_id)
            if vp:
                result.append(vp)
    except:
        pass
    return result


def get_sheet_schedule_instances(sheet):
    result = []
    try:
        elems = DB.FilteredElementCollector(doc).OfClass(DB.ScheduleSheetInstance).ToElements()
        for inst in elems:
            try:
                if inst.OwnerViewId != sheet.Id:
                    continue
            except:
                continue

            try:
                if inst.IsTitleblockRevisionSchedule:
                    continue
            except:
                pass

            result.append(inst)
    except:
        pass
    return result


def get_view_text_by_source(view, source_name):
    if source_name == u"Заголовок на листе":
        return get_parameter_as_string(view, u"Заголовок на листе").strip()
    elif source_name == u"Номер вида":
        return get_parameter_as_string(view, u"Номер вида").strip()
    elif source_name == u"Имя вида":
        return get_parameter_as_string(view, u"Имя вида").strip()
    return u""


def get_schedule_view_name(schedule_view):
    return get_parameter_as_string(schedule_view, u"Имя вида").strip()


def get_schedule_header_text(schedule_view):
    if not schedule_view:
        return u""
    try:
        table_data = schedule_view.GetTableData()
        if not table_data:
            return u""

        sec = table_data.GetSectionData(DB.SectionType.Header)
        if not sec:
            return u""

        first_row = sec.FirstRowNumber
        last_row = sec.LastRowNumber
        first_col = sec.FirstColumnNumber
        last_col = sec.LastColumnNumber

        for r in range(first_row, last_row + 1):
            for c in range(first_col, last_col + 1):
                txt = u""
                try:
                    txt = schedule_view.GetCellText(DB.SectionType.Header, r, c)
                except:
                    txt = u""
                txt = (txt or u"").strip()
                if txt:
                    return txt
    except:
        pass
    return u""


def get_schedule_text_by_source(schedule_view, source_name):
    if source_name == u"Заголовок таблицы":
        return cleanup_schedule_text(get_schedule_header_text(schedule_view))
    return cleanup_schedule_text(get_schedule_view_name(schedule_view))


def safe_json_loads(text, default_value):
    try:
        if not text:
            return default_value
        return json.loads(text)
    except:
        return default_value


def save_rules_to_config(viewport_rules, schedule_rules):
    try:
        cfg.viewport_rules_json = json.dumps(viewport_rules, ensure_ascii=False)
        cfg.schedule_rules_json = json.dumps(schedule_rules, ensure_ascii=False)
        script.save_config()
    except:
        pass


def load_rules_from_config():
    viewport_rules = safe_json_loads(getattr(cfg, "viewport_rules_json", ""), [])
    schedule_rules = safe_json_loads(getattr(cfg, "schedule_rules_json", ""), [])
    return viewport_rules, schedule_rules


class SheetItem(object):
    def __init__(self, sheet):
        self.sheet = sheet
        self.id_int = sheet.Id.IntegerValue
        self.number = sheet.SheetNumber
        self.name = sheet.Name
        self.section = get_sheet_section(sheet)
        self.checked = False

    @property
    def display(self):
        return u"{} - {}".format(self.number, self.name)


class ReportWindow(object):
    def __init__(self, title, text):
        string_reader = StringReader(REPORT_XAML)
        xml_reader = XmlReader.Create(string_reader)
        self.window = XamlReader.Load(xml_reader)

        self.window.Title = title
        self.tbReport = self.window.FindName("tbReport")
        self.btnOk = self.window.FindName("btnOk")

        self.tbReport.Text = text
        self.btnOk.Click += self.on_ok

    def on_ok(self, sender, args):
        self.window.Close()

    def show(self):
        self.window.ShowDialog()


class SheetRenumberWindow(object):
    def __init__(self):
        string_reader = StringReader(XAML)
        xml_reader = XmlReader.Create(string_reader)
        self.window = XamlReader.Load(xml_reader)

        self.tbSearch = self.window.FindName("tbSearch")
        self.sheetPanel = self.window.FindName("sheetPanel")
        self.tbCount = self.window.FindName("tbCount")
        self.tbStartNumber = self.window.FindName("tbStartNumber")
        self.tbPrefix = self.window.FindName("tbPrefix")

        self.btnSelectAll = self.window.FindName("btnSelectAll")
        self.btnClearAll = self.window.FindName("btnClearAll")
        self.btnFromSelection = self.window.FindName("btnFromSelection")
        self.btnRun = self.window.FindName("btnRun")
        self.btnClose = self.window.FindName("btnClose")

        self.viewportRulesPanel = self.window.FindName("viewportRulesPanel")
        self.scheduleRulesPanel = self.window.FindName("scheduleRulesPanel")
        self.btnAddViewportRule = self.window.FindName("btnAddViewportRule")
        self.btnAddScheduleRule = self.window.FindName("btnAddScheduleRule")
        self.btnRename = self.window.FindName("btnRename")
        self.btnClearSheetName = self.window.FindName("btnClearSheetName")

        self.hlTelegram = self.window.FindName("hlTelegram")
        self.hlChannel = self.window.FindName("hlChannel")

        self.viewport_type_names = get_viewport_type_names()
        self.schedule_type_names = get_schedule_type_names()

        self.items = [SheetItem(sheet) for sheet in get_all_sheets()]
        self.checkboxes = {}
        self.group_headers = {}
        self.group_expanders = {}
        self.group_expanded_states = {}
        self._updating_ui = False

        self.viewport_rule_rows = []
        self.schedule_rule_rows = []

        self.bind_events()
        self.load_rule_rows()
        self.refresh_list()

    def bind_events(self):
        self.tbSearch.TextChanged += self.on_search_changed
        self.btnSelectAll.Click += self.on_select_all
        self.btnClearAll.Click += self.on_clear_all
        self.btnFromSelection.Click += self.on_from_selection
        self.btnRun.Click += self.on_run
        self.btnClose.Click += self.on_close

        self.btnAddViewportRule.Click += self.on_add_viewport_rule
        self.btnAddScheduleRule.Click += self.on_add_schedule_rule
        self.btnRename.Click += self.on_rename
        self.btnClearSheetName.Click += self.on_clear_sheet_name

        if self.hlTelegram:
            self.hlTelegram.Click += self.on_open_telegram
        if self.hlChannel:
            self.hlChannel.Click += self.on_open_channel

    def open_link(self, url):
        try:
            psi = ProcessStartInfo()
            psi.FileName = url
            psi.UseShellExecute = True
            System.Diagnostics.Process.Start(psi)
        except:
            MessageBox.Show(
                u"Не удалось открыть ссылку:\n{}".format(url),
                u"Менеджер листов",
                MessageBoxButton.OK,
                MessageBoxImage.Warning
            )

    def on_open_telegram(self, sender, args):
        self.open_link("https://t.me/Basil_93")

    def on_open_channel(self, sender, args):
        self.open_link("https://t.me/BasilARCH")

    def get_filtered_items(self):
        search_text = (self.tbSearch.Text or u"").strip().lower()
        if not search_text:
            return self.items

        result = []
        for item in self.items:
            haystack = u"{} {} {}".format(item.section, item.number, item.name).lower()
            if search_text in haystack:
                result.append(item)
        return result

    def group_items(self, items):
        groups = {}
        order = []
        for item in items:
            sec = item.section
            if sec not in groups:
                groups[sec] = []
                order.append(sec)
            groups[sec].append(item)
        return order, groups

    def update_count(self):
        count = len([x for x in self.items if x.checked])
        self.tbCount.Text = u"Количество выбранных листов: {}".format(count)

    def get_group_state_for_header(self, items_in_group):
        checked_count = len([x for x in items_in_group if x.checked])
        return checked_count == len(items_in_group) and len(items_in_group) > 0

    def make_group_header(self, section_name, items_in_group):
        panel = DockPanel()
        panel.LastChildFill = True

        cb = CheckBox()
        cb.VerticalAlignment = VerticalAlignment.Center
        cb.Margin = Thickness(2, 0, 6, 0)
        cb.Tag = section_name
        cb.IsThreeState = False
        cb.IsChecked = self.get_group_state_for_header(items_in_group)
        cb.Checked += self.on_group_checkbox_changed
        cb.Unchecked += self.on_group_checkbox_changed

        DockPanel.SetDock(cb, Dock.Left)
        panel.Children.Add(cb)

        title = TextBlock()
        title.Text = u"{}   ({})".format(section_name, len(items_in_group))
        title.VerticalAlignment = VerticalAlignment.Center
        title.Margin = Thickness(0, 1, 0, 0)
        panel.Children.Add(title)

        self.group_headers[section_name] = cb
        return panel

    def refresh_group_headers_only(self):
        filtered_items = self.get_filtered_items()
        section_order, groups = self.group_items(filtered_items)

        self._updating_ui = True
        try:
            for section_name in section_order:
                if section_name in self.group_headers:
                    self.group_headers[section_name].IsChecked = self.get_group_state_for_header(groups[section_name])
        finally:
            self._updating_ui = False

    def save_group_expanded_states(self):
        for section_name, expander in self.group_expanders.items():
            try:
                self.group_expanded_states[section_name] = bool(expander.IsExpanded)
            except:
                pass

    def on_expander_expanded(self, sender, args):
        section_name = sender.Tag
        self.group_expanded_states[section_name] = True

    def on_expander_collapsed(self, sender, args):
        section_name = sender.Tag
        self.group_expanded_states[section_name] = False

    def refresh_list(self):
        self.save_group_expanded_states()

        self.sheetPanel.Children.Clear()
        self.checkboxes = {}
        self.group_headers = {}
        self.group_expanders = {}

        filtered_items = self.get_filtered_items()
        section_order, groups = self.group_items(filtered_items)

        self._updating_ui = True
        try:
            for section_name in section_order:
                group_items = groups[section_name]

                expander = Expander()
                expander.Tag = section_name
                expander.Margin = Thickness(0, 0, 0, 4)
                expander.Header = self.make_group_header(section_name, group_items)

                if section_name in self.group_expanded_states:
                    expander.IsExpanded = self.group_expanded_states[section_name]
                else:
                    expander.IsExpanded = True

                expander.Expanded += self.on_expander_expanded
                expander.Collapsed += self.on_expander_collapsed

                inner_panel = StackPanel()
                inner_panel.Margin = Thickness(24, 2, 0, 6)

                for item in group_items:
                    cb = CheckBox()
                    cb.Content = item.display
                    cb.IsChecked = item.checked
                    cb.Margin = Thickness(0, 2, 0, 2)
                    cb.Tag = item
                    cb.Checked += self.on_sheet_checkbox_changed
                    cb.Unchecked += self.on_sheet_checkbox_changed

                    inner_panel.Children.Add(cb)
                    self.checkboxes[item] = cb

                expander.Content = inner_panel
                self.sheetPanel.Children.Add(expander)
                self.group_expanders[section_name] = expander
        finally:
            self._updating_ui = False

        self.update_count()
        self.refresh_group_headers_only()

    def on_sheet_checkbox_changed(self, sender, args):
        if self._updating_ui:
            return

        item = sender.Tag
        item.checked = bool(sender.IsChecked)

        self.update_count()
        self.refresh_group_headers_only()

    def on_group_checkbox_changed(self, sender, args):
        if self._updating_ui:
            return

        section_name = sender.Tag
        value = bool(sender.IsChecked)

        for item in self.items:
            if item.section == section_name:
                item.checked = value

        self.refresh_list()

    def on_search_changed(self, sender, args):
        self.refresh_list()

    def on_select_all(self, sender, args):
        for item in self.get_filtered_items():
            item.checked = True
        self.refresh_list()

    def on_clear_all(self, sender, args):
        for item in self.get_filtered_items():
            item.checked = False
        self.refresh_list()

    def on_from_selection(self, sender, args):
        selected_ids = get_selected_sheet_ids()
        for item in self.items:
            item.checked = item.id_int in selected_ids
        self.refresh_list()

    def get_selected_sheets(self):
        return [item.sheet for item in self.items if item.checked]

    def reload_sheet_items(self):
        selected_ids = set([item.id_int for item in self.items if item.checked])

        self.items = [SheetItem(sheet) for sheet in get_all_sheets()]

        for item in self.items:
            if item.id_int in selected_ids:
                item.checked = True

        self.refresh_list()

    def on_run(self, sender, args):
        selected_sheets = self.get_selected_sheets()

        if not selected_sheets:
            MessageBox.Show(u"Не выбраны листы.", u"Менеджер листов", MessageBoxButton.OK, MessageBoxImage.Warning)
            return

        start_text = (self.tbStartNumber.Text or u"").strip()
        prefix = (self.tbPrefix.Text or u"").strip()

        try:
            start_number = int(start_text)
        except:
            MessageBox.Show(u"Начальный номер должен быть целым числом.", u"Менеджер листов", MessageBoxButton.OK, MessageBoxImage.Warning)
            return

        try:
            renumber_sheets_strict(selected_sheets, start_number, prefix)
            self.reload_sheet_items()
            MessageBox.Show(
                u"Готово. Перенумеровано листов: {}".format(len(selected_sheets)),
                u"Менеджер листов",
                MessageBoxButton.OK,
                MessageBoxImage.Information
            )
        except Exception as ex:
            MessageBox.Show(u"{}".format(ex), u"Менеджер листов", MessageBoxButton.OK, MessageBoxImage.Error)

    def get_default_viewport_rules(self):
        defaults = [
            {u"type_name": u"00_План (имя вида)", u"source": u"Заголовок на листе", u"format": u"Как есть", u"prefix": u""},
            {u"type_name": u"03_Разрез (номер вида х2)", u"source": u"Номер вида", u"format": u"X-X", u"prefix": u"Разрез"},
            {u"type_name": u"02_Узел/лист", u"source": u"Номер вида", u"format": u"Как есть", u"prefix": u"Узел"}
        ]
        result = []
        for rule in defaults:
            if rule[u"type_name"] in self.viewport_type_names:
                result.append(rule)
        return result

    def get_default_schedule_rules(self):
        defaults = [
            {u"type_name": u"Спецификация", u"source": u"Заголовок таблицы", u"prefix": u""}
        ]
        result = []
        for rule in defaults:
            if rule[u"type_name"] in self.schedule_type_names:
                result.append(rule)

        if not result and self.schedule_type_names:
            first_match = None
            for name in self.schedule_type_names:
                if u"Спецификация" in name:
                    first_match = name
                    break
            if first_match:
                result.append({u"type_name": first_match, u"source": u"Заголовок таблицы", u"prefix": u""})
            else:
                result.append({u"type_name": self.schedule_type_names[0], u"source": u"Заголовок таблицы", u"prefix": u""})

        return result

    def load_rule_rows(self):
        saved_viewport_rules, saved_schedule_rules = load_rules_from_config()

        if not saved_viewport_rules:
            saved_viewport_rules = self.get_default_viewport_rules()
        if not saved_schedule_rules:
            saved_schedule_rules = self.get_default_schedule_rules()

        if not saved_viewport_rules and self.viewport_type_names:
            saved_viewport_rules = [{
                u"type_name": self.viewport_type_names[0],
                u"source": u"Заголовок на листе",
                u"format": u"Как есть",
                u"prefix": u""
            }]

        if not saved_schedule_rules and self.schedule_type_names:
            saved_schedule_rules = [{
                u"type_name": self.schedule_type_names[0],
                u"source": u"Заголовок таблицы",
                u"prefix": u""
            }]

        for rule in saved_viewport_rules:
            self.add_rule_row(
                block_type="viewport",
                selected_name=rule.get("type_name", ""),
                source_name=rule.get("source", u"Заголовок на листе"),
                format_name=rule.get("format", u"Как есть"),
                prefix=rule.get("prefix", "")
            )

        for rule in saved_schedule_rules:
            self.add_rule_row(
                block_type="schedule",
                selected_name=rule.get("type_name", ""),
                source_name=rule.get("source", u"Заголовок таблицы"),
                format_name=u"",
                prefix=rule.get("prefix", "")
            )

    def get_rule_rows(self, block_type):
        return self.viewport_rule_rows if block_type == "viewport" else self.schedule_rule_rows

    def get_rule_panel(self, block_type):
        return self.viewportRulesPanel if block_type == "viewport" else self.scheduleRulesPanel

    def get_rule_options(self, block_type):
        return self.viewport_type_names if block_type == "viewport" else self.schedule_type_names

    def add_rule_row(self, block_type, selected_name=u"", source_name=u"", format_name=u"", prefix=u""):
        panel = self.get_rule_panel(block_type)
        rows = self.get_rule_rows(block_type)
        options = self.get_rule_options(block_type)

        row_panel = Grid()
        row_panel.Margin = Thickness(0, 0, 0, 6)

        if block_type == "viewport":
            for _ in range(5):
                row_panel.ColumnDefinitions.Add(ColumnDefinition())
            row_panel.ColumnDefinitions[0].Width = GridLength(210)
            row_panel.ColumnDefinitions[1].Width = GridLength(120)
            row_panel.ColumnDefinitions[2].Width = GridLength(90)
            row_panel.ColumnDefinitions[3].Width = GridLength(110)
            row_panel.ColumnDefinitions[4].Width = GridLength(30)
        else:
            for _ in range(4):
                row_panel.ColumnDefinitions.Add(ColumnDefinition())
            row_panel.ColumnDefinitions[0].Width = GridLength(210)
            row_panel.ColumnDefinitions[1].Width = GridLength(120)
            row_panel.ColumnDefinitions[2].Width = GridLength(110)
            row_panel.ColumnDefinitions[3].Width = GridLength(30)

        combo = ComboBox()
        combo.Height = 24
        combo.Margin = Thickness(0, 0, 6, 0)

        for item in options:
            combo.Items.Add(item)

        if selected_name and selected_name in options:
            combo.SelectedItem = selected_name
        elif combo.Items.Count > 0:
            combo.SelectedIndex = 0
        else:
            combo.SelectedIndex = -1

        row_panel.Children.Add(combo)
        Grid.SetColumn(combo, 0)

        source_combo = None
        format_combo = None

        if block_type == "viewport":
            source_combo = ComboBox()
            source_combo.Height = 24
            source_combo.Margin = Thickness(0, 0, 6, 0)
            for item in VIEW_TEXT_SOURCES:
                source_combo.Items.Add(item)
            source_combo.SelectedItem = source_name if source_name in VIEW_TEXT_SOURCES else u"Заголовок на листе"
            row_panel.Children.Add(source_combo)
            Grid.SetColumn(source_combo, 1)

            format_combo = ComboBox()
            format_combo.Height = 24
            format_combo.Margin = Thickness(0, 0, 6, 0)
            for item in VIEW_TEXT_FORMATS:
                format_combo.Items.Add(item)
            format_combo.SelectedItem = format_name if format_name in VIEW_TEXT_FORMATS else u"Как есть"
            row_panel.Children.Add(format_combo)
            Grid.SetColumn(format_combo, 2)
        else:
            source_combo = ComboBox()
            source_combo.Height = 24
            source_combo.Margin = Thickness(0, 0, 6, 0)
            for item in SCHEDULE_TEXT_SOURCES:
                source_combo.Items.Add(item)
            source_combo.SelectedItem = source_name if source_name in SCHEDULE_TEXT_SOURCES else u"Заголовок таблицы"
            row_panel.Children.Add(source_combo)
            Grid.SetColumn(source_combo, 1)

        tb_prefix = TextBox()
        tb_prefix.Height = 24
        tb_prefix.Margin = Thickness(0, 0, 6, 0)
        tb_prefix.Text = prefix or u""
        row_panel.Children.Add(tb_prefix)
        Grid.SetColumn(tb_prefix, 3 if block_type == "viewport" else 2)

        btn_delete = Button()
        btn_delete.Content = u"X"
        btn_delete.Width = 26
        btn_delete.Height = 24
        row_panel.Children.Add(btn_delete)
        Grid.SetColumn(btn_delete, 4 if block_type == "viewport" else 3)

        row_data = {
            "block_type": block_type,
            "panel": row_panel,
            "combo": combo,
            "source_combo": source_combo,
            "format_combo": format_combo,
            "prefix": tb_prefix,
            "delete": btn_delete
        }

        combo.Tag = row_data
        btn_delete.Tag = row_data

        combo.SelectionChanged += self.on_rule_selection_changed
        btn_delete.Click += self.on_delete_rule

        rows.append(row_data)
        panel.Children.Add(row_panel)

    def on_add_viewport_rule(self, sender, args):
        self.add_rule_row("viewport", u"", u"Заголовок на листе", u"Как есть", u"")

    def on_add_schedule_rule(self, sender, args):
        self.add_rule_row("schedule", u"", u"Заголовок таблицы", u"", u"")

    def on_delete_rule(self, sender, args):
        row = sender.Tag
        if not row:
            return

        block_type = row["block_type"]
        rows = self.get_rule_rows(block_type)
        panel = self.get_rule_panel(block_type)

        try:
            rows.remove(row)
        except:
            pass

        try:
            panel.Children.Remove(row["panel"])
        except:
            pass

    def on_rule_selection_changed(self, sender, args):
        if self._updating_ui:
            return

        row = sender.Tag
        if not row:
            return

        block_type = row["block_type"]
        rows = self.get_rule_rows(block_type)
        current_value = sender.SelectedItem

        if not current_value:
            return

        same_count = 0
        for r in rows:
            if r["combo"].SelectedItem == current_value:
                same_count += 1

        if same_count > 1:
            self._updating_ui = True
            try:
                sender.SelectedIndex = -1
            finally:
                self._updating_ui = False

            forms.alert(
                u'Тип "{}" уже выбран в этом блоке.'.format(current_value),
                title=u"Менеджер листов",
                warn_icon=True
            )

    def collect_rules(self):
        viewport_rules = []
        schedule_rules = []

        for row in self.viewport_rule_rows:
            type_name = row["combo"].SelectedItem
            source_name = row["source_combo"].SelectedItem if row["source_combo"] else u"Заголовок на листе"
            format_name = row["format_combo"].SelectedItem if row["format_combo"] else u"Как есть"
            prefix = (row["prefix"].Text or u"").strip()

            if type_name:
                viewport_rules.append({
                    "type_name": type_name,
                    "source": source_name,
                    "format": format_name,
                    "prefix": prefix
                })

        for row in self.schedule_rule_rows:
            type_name = row["combo"].SelectedItem
            source_name = row["source_combo"].SelectedItem if row["source_combo"] else u"Заголовок таблицы"
            prefix = (row["prefix"].Text or u"").strip()

            if type_name:
                schedule_rules.append({
                    "type_name": type_name,
                    "source": source_name,
                    "prefix": prefix
                })

        return viewport_rules, schedule_rules

    def validate_rules(self, viewport_rules, schedule_rules):
        viewport_names = [r["type_name"] for r in viewport_rules]
        schedule_names = [r["type_name"] for r in schedule_rules]

        if len(viewport_names) != len(set(viewport_names)):
            raise Exception(u"В блоке видов есть повторяющиеся типы.")
        if len(schedule_names) != len(set(schedule_names)):
            raise Exception(u"В блоке спецификаций есть повторяющиеся типы.")

    def order_viewport_rules(self, viewport_rules):
        ordered = []
        used = set()

        for fixed_name in FIXED_VIEWPORT_ORDER:
            for rule in viewport_rules:
                if rule["type_name"] == fixed_name:
                    ordered.append(rule)
                    used.add(fixed_name)

        for rule in viewport_rules:
            if rule["type_name"] not in used:
                ordered.append(rule)

        return ordered

    def build_sheet_name(self, sheet, viewport_rules, schedule_rules, duplicate_map, empty_items):
        parts = []

        ordered_viewport_rules = self.order_viewport_rules(viewport_rules)
        sheet_viewports = get_sheet_viewports(sheet)

        for rule in ordered_viewport_rules:
            rule_type_name = rule["type_name"]
            rule_source = rule.get("source", u"Заголовок на листе")
            rule_format = rule.get("format", u"Как есть")
            rule_prefix = rule["prefix"]
            local_parts = []

            for viewport in sheet_viewports:
                vp_type_name = get_viewport_type_name(viewport)
                if vp_type_name != rule_type_name:
                    continue

                view = None
                try:
                    view = doc.GetElement(viewport.ViewId)
                except:
                    view = None

                raw_text = get_view_text_by_source(view, rule_source)
                formatted_text = apply_text_format(raw_text, rule_format)

                if not formatted_text:
                    empty_items.append({
                        "sheet_number": sheet.SheetNumber,
                        "sheet_section": get_sheet_section(sheet),
                        "sheet_name": sheet.Name,
                        "source_kind": u"Вид",
                        "source_name": get_element_name(view),
                        "type_name": vp_type_name,
                        "param_name": rule_source
                    })
                    continue

                final_text = add_prefix(rule_prefix, formatted_text)
                if final_text:
                    local_parts.append((final_text, view, vp_type_name))

            local_parts.sort(key=lambda x: natural_sort_key(x[0]))

            for final_text, view, vp_type_name in local_parts:
                parts.append(final_text)
                duplicate_map.setdefault(final_text, []).append({
                    "sheet_number": sheet.SheetNumber,
                    "sheet_section": get_sheet_section(sheet),
                    "sheet_name": sheet.Name,
                    "source_kind": u"Вид",
                    "source_name": get_element_name(view),
                    "type_name": vp_type_name
                })

        schedule_instances = get_sheet_schedule_instances(sheet)
        schedule_entries = []

        for rule in schedule_rules:
            rule_type_name = rule["type_name"]
            rule_source = rule.get("source", u"Заголовок таблицы")
            rule_prefix = rule["prefix"]

            for inst in schedule_instances:
                sched_type_name = get_schedule_instance_type_name(inst)
                if sched_type_name != rule_type_name:
                    continue

                schedule_view = None
                try:
                    schedule_view = doc.GetElement(inst.ScheduleId)
                except:
                    schedule_view = None

                if not schedule_view:
                    continue

                sched_text = get_schedule_text_by_source(schedule_view, rule_source)

                if not sched_text:
                    empty_items.append({
                        "sheet_number": sheet.SheetNumber,
                        "sheet_section": get_sheet_section(sheet),
                        "sheet_name": sheet.Name,
                        "source_kind": u"Спецификация",
                        "source_name": get_element_name(schedule_view),
                        "type_name": sched_type_name,
                        "param_name": rule_source
                    })
                    continue

                final_text = add_prefix(rule_prefix, sched_text)
                if final_text:
                    schedule_entries.append((final_text, schedule_view, sched_type_name))

        schedule_entries.sort(key=lambda x: schedule_priority_key(x[0]))

        for final_text, schedule_view, sched_type_name in schedule_entries:
            parts.append(final_text)
            duplicate_map.setdefault(final_text, []).append({
                "sheet_number": sheet.SheetNumber,
                "sheet_section": get_sheet_section(sheet),
                "sheet_name": sheet.Name,
                "source_kind": u"Спецификация",
                "source_name": get_element_name(schedule_view),
                "type_name": sched_type_name
            })

        return build_sheet_title(parts)

    def make_report_text(self, renamed_count, unchanged_count, empty_items, duplicate_map):
        lines = []
        lines.append(u"Переименование завершено.")
        lines.append(u"Переименовано листов: {}".format(renamed_count))
        lines.append(u"Листов без изменений: {}".format(unchanged_count))

        duplicate_items = []
        for name_text, occurrences in duplicate_map.items():
            if len(occurrences) > 1:
                duplicate_items.append((name_text, occurrences))

        if empty_items:
            lines.append(u"")
            lines.append(u"=== ЭЛЕМЕНТЫ С ПУСТЫМИ ПАРАМЕТРАМИ ===")
            for item in empty_items:
                lines.append(
                    u'Лист "{}" | Раздел "{}" | {} "{}" | Тип "{}" | пустой параметр "{}"'.format(
                        item["sheet_number"],
                        item["sheet_section"],
                        item["source_kind"],
                        item["source_name"],
                        item["type_name"],
                        item["param_name"]
                    )
                )

        if duplicate_items:
            lines.append(u"")
            lines.append(u"=== ПОВТОРЫ НАЗВАНИЙ ЭЛЕМЕНТОВ ===")
            duplicate_items.sort(key=lambda x: natural_sort_key(x[0]))

            for text_value, occurrences in duplicate_items:
                lines.append(u"")
                lines.append(u'Название: "{}"'.format(text_value))
                for occ in occurrences:
                    lines.append(
                        u'  - Лист "{}" | Раздел "{}" | {} "{}" | Тип "{}"'.format(
                            occ["sheet_number"],
                            occ["sheet_section"],
                            occ["source_kind"],
                            occ["source_name"],
                            occ["type_name"]
                        )
                    )

        return u"\n".join(lines)

    def on_rename(self, sender, args):
        selected_sheets = self.get_selected_sheets()

        if not selected_sheets:
            MessageBox.Show(u"Не выбраны листы.", u"Менеджер листов", MessageBoxButton.OK, MessageBoxImage.Warning)
            return

        viewport_rules, schedule_rules = self.collect_rules()

        if not viewport_rules and not schedule_rules:
            MessageBox.Show(u"Не задано ни одного правила для переименования.", u"Менеджер листов", MessageBoxButton.OK, MessageBoxImage.Warning)
            return

        try:
            self.validate_rules(viewport_rules, schedule_rules)
        except Exception as ex:
            MessageBox.Show(u"{}".format(ex), u"Менеджер листов", MessageBoxButton.OK, MessageBoxImage.Error)
            return

        save_rules_to_config(viewport_rules, schedule_rules)

        duplicate_map = {}
        empty_items = []
        rename_data = []
        unchanged_count = 0

        for sheet in selected_sheets:
            new_name = self.build_sheet_name(sheet, viewport_rules, schedule_rules, duplicate_map, empty_items)
            if new_name and new_name != sheet.Name:
                rename_data.append((sheet, new_name))
            else:
                unchanged_count += 1

        renamed_count = 0

        if rename_data:
            try:
                with revit.Transaction(u"Переименование листов"):
                    for sheet, new_name in rename_data:
                        sheet.Name = new_name
                        renamed_count += 1
            except Exception as ex:
                MessageBox.Show(
                    u"Ошибка при переименовании:\n{}".format(ex),
                    u"Менеджер листов",
                    MessageBoxButton.OK,
                    MessageBoxImage.Error
                )
                return

        self.reload_sheet_items()

        report_text = self.make_report_text(
            renamed_count,
            unchanged_count,
            empty_items,
            duplicate_map
        )

        has_duplicates = False
        for k, v in duplicate_map.items():
            if len(v) > 1:
                has_duplicates = True
                break

        if empty_items or has_duplicates:
            ReportWindow(u"Отчёт по переименованию листов", report_text).show()
        else:
            MessageBox.Show(
                u"Готово. Переименовано листов: {}".format(renamed_count),
                u"Менеджер листов",
                MessageBoxButton.OK,
                MessageBoxImage.Information
            )

    def on_clear_sheet_name(self, sender, args):
        selected_sheets = self.get_selected_sheets()

        if not selected_sheets:
            MessageBox.Show(u"Не выбраны листы.", u"Менеджер листов", MessageBoxButton.OK, MessageBoxImage.Warning)
            return

        result = MessageBox.Show(
            u"Очистить имя листа у выбранных листов?",
            u"Менеджер листов",
            MessageBoxButton.YesNo,
            MessageBoxImage.Question
        )

        if result != MessageBoxResult.Yes:
            return

        cleared_count = 0

        try:
            with revit.Transaction(u"Очистка имени листа"):
                for sheet in selected_sheets:
                    if sheet.Name:
                        sheet.Name = u""
                        cleared_count += 1

            self.reload_sheet_items()

            MessageBox.Show(
                u"Готово. Очищено имён листов: {}".format(cleared_count),
                u"Менеджер листов",
                MessageBoxButton.OK,
                MessageBoxImage.Information
            )

        except Exception as ex:
            MessageBox.Show(
                u"Ошибка при очистке имени листа:\n{}".format(ex),
                u"Менеджер листов",
                MessageBoxButton.OK,
                MessageBoxImage.Error
            )

    def on_close(self, sender, args):
        viewport_rules, schedule_rules = self.collect_rules()
        save_rules_to_config(viewport_rules, schedule_rules)
        self.window.Close()

    def show(self):
        self.window.ShowDialog()


SheetRenumberWindow().show()