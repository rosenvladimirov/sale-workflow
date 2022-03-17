# Copyright 2022 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Sale Order Location Destination',
    'summary': """
        Add planing for sale order pickings""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/sale-workflow',
    'depends': [
        'sale',
        'sale_stock',
        'stock',
        'mail',
        'web_widget_x2many_2d_matrix',
    ],
    'data': [
        'security/ir.model.access.csv',
        'views/sale_order_picking_planner.xml',
    ],
    'demo': [
    ],
}
