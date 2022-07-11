# Copyright 2022 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

{
    'name': 'Sale Order Line Date Product Set',
    'summary': """
        Add support for product set in line date""",
    'version': '11.0.1.0.6',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/sale-workflow',
    'depends': [
        'sale_order_line_date',
        'sale_product_set',
    ],
    'data': [
        'views/sale_order_line_date.xml',
        'views/product_set.xml',
    ],
    'demo': [
    ],
    'post_init_hook': 'post_init_hook',
}
