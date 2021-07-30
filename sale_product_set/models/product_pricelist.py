# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models, _


import logging
_logger = logging.getLogger(__name__)



class PricelistItem(models.Model):
    _inherit = "product.pricelist.item"

    product_set_id = fields.Many2one('product.set', string='Product Set')
