# Copyright 2022 Rosen Vladimirov, BioPrint Ltd.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

{
    'name': 'Sale Order Line Date Destinations',
    'summary': """
        Clue betwen sale_order_line_date and sale_order_location_destination""",
    'version': '11.0.1.0.0',
    'license': 'AGPL-3',
    'author': 'Rosen Vladimirov, BioPrint Ltd.,Odoo Community Association (OCA)',
    'website': 'https://github.com/rosenvladimirov/sale-workflow',
    'depends': [
        'sale_order_line_date',
        'sale_order_location_destination',
        'mail',
    ],
    'data': [
        'views/sale_order_picking_planner.xml'
    ],
    'demo': [
    ],
}
