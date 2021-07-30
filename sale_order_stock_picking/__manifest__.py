# Copyright 2021 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Sale Order Stock Picking',
    'summary': """
        Multi record create pickings from sale orders""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/sale-workflow',
    'depends': [
        'sale',
        'sale_order_rebuild_picking',
        'account_recalculate_stock_move',
    ],
    'data': [
        'wizard/sale_order_stock_picking.xml',
    ],
    'demo': [
    ],
}
