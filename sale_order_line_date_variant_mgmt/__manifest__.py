# Copyright 2021 Rosen Vladimirov
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Sale Order Line Date Variant Mgmt',
    'summary': """
        Clue between sale_order_line_date and sale_order_variant_mgmt""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/sale-workflow',
    'depends': [
        'sale_order_variant_mgmt',
        'sale_order_line_date',
    ],
    'data': [
        'views/sale_order_line_date.xml',
        'wizard/sale_manage_variant_view.xml',
    ],
    'demo': [
    ],
}
